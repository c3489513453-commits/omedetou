from __future__ import annotations
import json
from pathlib import Path
from jsonschema import ValidationError

from omedetou_cards.candidate import check_candidate, extract_candidate_json
from omedetou_cards.finalize import finalize_document
from omedetou_cards.highlights import enrich_card_highlights
from omedetou_cards.reading import enrich_card_readings, example_reading_advisory
from omedetou_cards.schema import validate_document
from omedetou_cards.scanned_context import partition_scanned_candidate

from .card_service import CardService
from .models import Card, ImportBatch, JobStatus, ProcessingJob, SourceFile, Textbook
from sqlalchemy import select


class ProcessingPipeline:
    def __init__(self, session_factory, output_root: Path, dify_client, adapters: dict, upload_root: Path | None = None, private_publication_handler=None):
        self.session_factory, self.output_root = session_factory, Path(output_root)
        self.dify_client, self.adapters = dify_client, adapters
        self.upload_root = Path(upload_root) if upload_root else Path(output_root)
        self.private_publication_handler = private_publication_handler

    @staticmethod
    def _write(path: Path, value: str) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix + ".tmp")
        temporary.write_text(value, encoding="utf-8")
        temporary.replace(path)
        return path

    def run(self, job_id: int) -> None:
        session = self.session_factory()
        try:
            job = session.get(ProcessingJob, job_id)
            if job is None: raise KeyError(job_id)
            if job.status != JobStatus.QUEUED:
                return
            source_record = session.get(SourceFile, job.source_file_id)
            textbook = session.get(Textbook, job.textbook_id) if job.textbook_id else None
            private = textbook is not None and textbook.owner_user_id is not None
            from .textbook_materials import material_for_source, refresh_material_levels
            material = material_for_source(session, job.textbook_id, job.source_file_id) if private else None
            if material and material.removed_at is not None:
                job.status = JobStatus.FAILED
                job.error_summary = '用户已移除此材料，不再生成学习内容'
                session.commit()
                return
            if source_record is None: raise ValueError("原始资料不存在")
            job_root = (self.output_root / "jobs" / str(job.id)).resolve()
            job_root.mkdir(parents=True, exist_ok=True)
            paths = dict(job.artifact_paths or {})
            source = Path(source_record.stored_path)
            if not source.is_absolute(): source = (self.upload_root / source).resolve()
            job.source_sha256 = source_record.sha256
            from .input_checks import InputCheckError, input_blocked, manual_input_approved
            if input_blocked(job):
                previous=(job.result_summary or {})['input_check']
                raise InputCheckError(previous['decision'],previous['reason_code'])

            intermediate = Path(paths["intermediate"]) if paths.get("intermediate") and Path(paths["intermediate"]).exists() else None
            if intermediate is None:
                job.status = JobStatus.PARSING; session.commit()
                intermediate = self.adapters[job.document_type].prepare(job, source, job_root)
                paths["intermediate"] = str(intermediate); job.artifact_paths = dict(paths); job.last_safe_stage = "parsed"; session.commit()

            candidate_path = Path(paths["candidate"]) if paths.get("candidate") and Path(paths["candidate"]).exists() else None
            if candidate_path is None:
                job.status = JobStatus.GENERATING; session.commit()
                if callable(getattr(self.dify_client,'run_checked',None)):
                    raw,verdict = self.dify_client.run_checked(intermediate, f"admin-job-{job.id}",input_review_approved=manual_input_approved(job))
                    job.result_summary = {**(job.result_summary or {}),'input_check':{**verdict,'source_sha256':source_record.sha256}}
                else:
                    raw = self.dify_client.run(intermediate, f"admin-job-{job.id}")
                candidate_path = self._write(job_root / "candidate.json", raw)
                paths["candidate"] = str(candidate_path); job.artifact_paths = dict(paths); job.last_safe_stage = "generated"; session.commit()

            job.status = JobStatus.VALIDATING; session.commit()
            envelope = json.loads(intermediate.read_text(encoding="utf-8"))
            raw_candidate = candidate_path.read_text(encoding="utf-8")
            candidate = extract_candidate_json(raw_candidate)
            normalized_candidate = json.dumps(candidate, ensure_ascii=False, indent=2) + "\n"
            if raw_candidate != normalized_candidate:
                self._write(candidate_path, normalized_candidate)
            review_candidate = None
            if job.document_type == "scanned_pdf":
                candidate, review_candidate = partition_scanned_candidate(candidate, envelope)
            else:
                checked, errors = check_candidate(normalized_candidate, "chunk_0001")
                if errors: raise ValueError("Dify 候选 JSON 校验失败：" + "；".join(error.message for error in errors[:3]))
                candidate = checked
            generated_at = job.updated_at.astimezone().isoformat(timespec="seconds")
            if not candidate.get('cards') and not (review_candidate or {}).get('cards'):
                raise ValueError('未提取到可导入的语法，未创建卡片。请检查识别结果是否包含正文、表格内容及语法含义，再重新处理。')
            document_identity = {
                "title": envelope["document"]["title"],
                "type": envelope["document"]["type"],
            }
            capability_notes = []
            if private or job.auto_complete:
                from .source_capabilities import optional_source_warning
                for extracted in candidate.get('cards', []) + (review_candidate or {}).get('cards', []):
                    review = extracted.get('review') or {}
                    optional = [issue for issue in review.get('issues', []) if optional_source_warning(issue, extracted)]
                    if optional:
                        review['issues'] = [issue for issue in review.get('issues', []) if issue not in optional]
                        if not review['issues']:
                            review['status'] = 'ready'
                        capability_notes.append({'grammar': extracted.get('content', {}).get('grammar'), 'issues': optional})
            final, stats = finalize_document(document_identity, [candidate], generated_at)
            for card in final["cards"]:
                card["source"]["book_title"] = job.book_title or job.document_title
                if private or job.auto_complete:
                    from .source_capabilities import infer_learning_modes
                    card['source']['learning_modes'] = infer_learning_modes(card)
                if private:
                    from omedetou_cards.ids import build_card_id
                    card["id"] = build_card_id(card["source"], card["content"]["grammar"], card["content"].get("variants", []))
            if review_candidate is None:
                review_candidate = {"candidate_version": "1.0", "document": envelope["document"], "cards": []}
            enriched_review_cards = []
            for review_card in review_candidate.get("cards", []):
                review_card["source"]["book_title"] = job.book_title or job.document_title
                if private:
                    from omedetou_cards.ids import build_card_id
                    content = review_card.get("content", {})
                    review_card["id"] = build_card_id(review_card["source"], content.get("grammar") or "未命名语法", content.get("variants", []))
                enriched_card, highlight_issues = enrich_card_highlights(review_card)
                if highlight_issues:
                    enriched_card.setdefault("review", {}).setdefault("issues", []).extend(
                        f"highlight:{issue.code}: {issue.message}" for issue in highlight_issues
                    )
                    enriched_card["review"]["status"] = "needs_review"
                enriched_card, reading_issues = enrich_card_readings(review_card)
                if reading_issues:
                    enriched_card.setdefault("review", {}).setdefault("issues", []).extend(
                        f"reading:{issue.code}: {issue.message}" for issue in reading_issues
                    )
                    enriched_card["review"]["issues"] = list(dict.fromkeys(enriched_card["review"]["issues"]))
                    if any(not example_reading_advisory(f"reading:{issue.code}: {issue.message}") for issue in reading_issues):
                        enriched_card["review"]["status"] = "needs_review"
                enriched_review_cards.append(enriched_card)
                if private or job.auto_complete:
                    from .source_capabilities import infer_learning_modes
                    enriched_card['source']['learning_modes'] = infer_learning_modes(enriched_card)
            review_candidate["cards"] = enriched_review_cards
            valid_cards = []
            for card in final["cards"]:
                if any(str(issue).startswith(("reading:", "highlight:")) and not example_reading_advisory(issue) for issue in card.get("review", {}).get("issues", [])):
                    review_candidate["cards"].append(card)
                    continue
                try:
                    validate_document({**final, "cards": [card]})
                    valid_cards.append(card)
                except ValidationError as exc:
                    path = list(exc.absolute_path)
                    if "meaning" in path:
                        issue = "含义为空，需要人工补充"
                    elif "grammar" in path:
                        issue = "语法标题为空，需要人工补充"
                    else:
                        issue = f"字段不符合最终格式，需要人工补充：{exc.message}"
                    card["review"]["status"] = "needs_review"
                    card["review"]["issues"] = list(dict.fromkeys(card["review"].get("issues", []) + [issue]))
                    review_candidate["cards"].append(card)
            final["cards"] = valid_cards
            validate_document(final)
            final_path = self._write(job_root / "final.json", json.dumps(final, ensure_ascii=False, indent=2) + "\n")
            paths["final"] = str(final_path)
            review_count = len((review_candidate or {}).get("cards", []))
            if review_count:
                review_path = self._write(job_root / "review-candidates.json", json.dumps(review_candidate, ensure_ascii=False, indent=2) + "\n")
                paths["review_candidates"] = str(review_path)
            job.artifact_paths = dict(paths); job.last_safe_stage = "validated"; session.commit()

            batch = ImportBatch(filename=source_record.filename, kind="processing", source_file_id=source_record.id, processing_job_id=job.id)
            session.add(batch); session.flush()
            imported = CardService(session).import_document(final, filename=source_record.filename, allow_candidate=True, source_file_id=source_record.id, import_batch_id=batch.id, commit=False)
            review_import = CardService(session).import_document(review_candidate, filename=source_record.filename, allow_candidate=True, source_file_id=source_record.id, import_batch_id=batch.id, commit=False) if review_count else None
            result = {**{key:value for key,value in (job.result_summary or {}).items() if key in {'input_check','input_check_override'}}, "imported": imported.imported + (review_import.imported if review_import else 0), "issues": imported.issues + (review_import.issues if review_import else 0), "conflicts": imported.conflicts + (review_import.conflicts if review_import else 0), "formal_cards": len(final["cards"]), "review_candidates": review_count, **stats}
            if private or job.auto_complete:
                result['capability_notes'] = capability_notes
            job.result_summary = result; job.last_safe_stage = "imported"; job.error_summary = None
            job.status = JobStatus.WAITING_REVIEW if result["issues"] or review_count or stats["review_count"] else JobStatus.COMPLETED
            if private or job.auto_complete:
                # CardService.publish commits each card. Keep the job recoverable
                # until the complete import has passed publication checks.
                job.status = JobStatus.VALIDATING
                if not job.coverage_levels:
                    textbook.levels = sorted(set((textbook.levels or []) + [card["source"]["level"] for card in final["cards"] if card.get("source", {}).get("level") in {"N1", "N2", "N3", "N4", "N5"}]))
                published = 0
                failures = []
                for card in list(session.scalars(select(Card).where(Card.import_batch_id == batch.id))):
                    if card.id not in {item["id"] for item in final["cards"]}:
                        continue
                    try:
                        from .grammar_release import ensure_release
                        release=ensure_release(session,card,auto_release=True,preserve_live=False)
                        CardService(session).publish(card.id)
                        release.prepared_version=card.version_number
                        published += 1
                    except Exception as exc:
                        failures.append({'card_id': card.id, 'error': str(exc)})
                job.result_summary = {**result, "published": published, "publication_failures": failures}
                if failures or review_count or result["conflicts"] or published != len(final["cards"]) or not published:
                    job.status = JobStatus.FAILED
                    job.error_summary = f"已准备 {published} 条语法，其余内容需核对；已就绪语法会独立发布。" + ("；".join(item['error'] for item in failures[:2]) if failures else "")
                else:
                    job.status = JobStatus.COMPLETED
                if private:
                    refresh_material_levels(session, textbook)
            scheduling = bool((private or job.auto_complete) and self.private_publication_handler and job.status == JobStatus.COMPLETED)
            if scheduling:
                job.status = JobStatus.VALIDATING
            session.commit()
            if (private or job.auto_complete) and self.private_publication_handler:
                self.private_publication_handler(textbook.id)
            if scheduling:
                job.status = JobStatus.COMPLETED
                session.commit()
        except Exception as exc:
            session.rollback()
            job = session.get(ProcessingJob, job_id)
            if job is not None:
                from .input_checks import InputCheckError
                if isinstance(exc,InputCheckError):
                    job.status = JobStatus.WAITING_REVIEW if exc.decision=='review' else JobStatus.FAILED
                    job.result_summary = {**(job.result_summary or {}),'input_check':exc.result(job.source_sha256)}
                else:
                    job.status = JobStatus.FAILED
                job.error_summary = str(exc)[:1000]; session.commit()
        finally:
            session.close()
