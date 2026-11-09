function optionalText(value) {
  return typeof value === "string" && value.trim() ? value.trim() : null;
}

function textList(value) {
  return Array.isArray(value)
    ? value.filter((item) => typeof item === "string" && item.trim()).map((item) => item.trim())
    : [];
}

function requiredText(value, fieldName) {
  const text = optionalText(value);
  if (!text) {
    throw new TypeError(`${fieldName} must contain display text`);
  }
  return text;
}

function highlightList(value) {
  if (!Array.isArray(value)) return Object.freeze([]);

  return Object.freeze(value.map((highlight) => Object.freeze({
    kind: highlight?.kind,
    group: highlight?.group,
    start: highlight?.start,
    end: highlight?.end,
    surface: highlight?.surface
  })));
}

function audioAsset(value) {
  const url = optionalText(value?.url);
  if (!url) return null;
  return Object.freeze({
    url,
    sha256: optionalText(value?.sha256),
    mime_type: optionalText(value?.mime_type) ?? "audio/mpeg"
  });
}

export function normalizeCard(card) {
  if (!card || typeof card !== "object") {
    throw new TypeError("card must be an object");
  }

  const content = card.content ?? {};
  const usages = Array.isArray(content.usages) ? content.usages : [];

  if (!usages.length) {
    throw new TypeError("content.usages must contain at least one usage");
  }

  return Object.freeze({
    id: requiredText(card.id, "id"),
    audio: Object.freeze({ title: audioAsset(card.audio?.title) }),
    content: Object.freeze({
      grammar: requiredText(content.grammar, "content.grammar"),
      reading: optionalText(content.reading),
      variants: Object.freeze(textList(content.variants)),
      usages: Object.freeze(
        usages.map((usage, index) =>
          Object.freeze({
            meaning: requiredText(usage?.meaning, `content.usages[${index}].meaning`),
            connection: optionalText(usage?.connection),
            collocations: Object.freeze(textList(usage?.collocations)),
            example: Object.freeze({
              ja: optionalText(usage?.example?.ja),
              reading: optionalText(usage?.example?.reading),
              zh: optionalText(usage?.example?.zh),
              highlights: highlightList(usage?.example?.highlights),
              audio: audioAsset(usage?.example?.audio)
            }),
            notes: optionalText(usage?.notes)
          })
        )
      )
    }),
    source: Object.freeze({
      ...(card.source ?? {}),
      display: requiredText(card.source?.display, "source.display")
    }),
    review: Object.freeze({
      ...(card.review ?? {}),
      status: card.review?.status === "needs_review" ? "needs_review" : "ready",
      issues: Object.freeze(textList(card.review?.issues))
    })
  });
}

export function normalizeDocument(documentData) {
  if (!documentData || typeof documentData !== "object") {
    throw new TypeError("document data must be an object");
  }

  return Object.freeze({
    schema_version: requiredText(documentData.schema_version, "schema_version"),
    generated_at: optionalText(documentData.generated_at),
    document: Object.freeze({
      title: requiredText(documentData.document?.title, "document.title"),
      type: requiredText(documentData.document?.type, "document.type")
    }),
    cards: Object.freeze((documentData.cards ?? []).flatMap((rawCard) => {
      const card = normalizeCard(rawCard);
      return card.content.usages.map((usage, usageIndex) => Object.freeze({
        ...card,
        id: `${card.id}__usage_${usageIndex + 1}`,
        parent_id: card.id,
        usage_index: usageIndex,
        content: Object.freeze({
          grammar: card.content.grammar,
          reading: card.content.reading,
          variants: card.content.variants,
          usages: Object.freeze([usage])
        })
      }));
    }))
  });
}
