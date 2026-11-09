import { normalizeDocument } from "../lib/card-model.js";
import { httpError } from "./http-error.js";

export class LearningCardsError extends Error {
  constructor(message, { code = "learning_cards_error", status = null, cause } = {}) {
    super(message, { cause });
    this.name = "LearningCardsError";
    this.code = code;
    this.status = status;
  }
}

export async function loadLearningCards({ fetchImpl = globalThis.fetch } = {}) {
  let response;
  try {
    response = await fetchImpl("/api/learning/cards", {
      headers: { accept: "application/json" }
    });
  } catch (cause) {
    throw new LearningCardsError("Unable to reach the learning cards API", {
      code: "network_error",
      cause
    });
  }

  if (!response.ok) {
    throw await httpError(response, `Learning cards API returned HTTP ${response.status}`, LearningCardsError);
  }

  let documentData;
  try {
    documentData = await response.json();
  } catch (cause) {
    throw new LearningCardsError("Learning cards API returned invalid JSON", {
      code: "invalid_json",
      cause
    });
  }

  if (documentData?.schema_version !== "1.2") {
    throw new LearningCardsError("Learning cards API must return Schema 1.2", {
      code: "unsupported_schema"
    });
  }

  return normalizeDocument(documentData);
}
