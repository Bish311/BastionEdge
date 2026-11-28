import { ApiError } from "@/lib/api-client";
import { revealInvisible } from "@/lib/format";

const HTTP_TOO_LARGE = 413;
const HTTP_UNSUPPORTED = 415;
const HTTP_UNPROCESSABLE = 422;
const NETWORK_ERROR_STATUS = 0;
const UNREACHABLE = "Could not reach the BastionEdge API.";
const UNEXPECTED = "Unexpected error.";

export function scanErrorMessage(error: unknown): string {
  if (!(error instanceof ApiError)) {
    return UNEXPECTED;
  }
  if (error.status === HTTP_TOO_LARGE) {
    return "File is larger than 10 MB.";
  }
  if (error.status === HTTP_UNSUPPORTED) {
    return "That file is not a PDF.";
  }
  if (error.status === NETWORK_ERROR_STATUS) {
    return UNREACHABLE;
  }
  return `Scan failed (HTTP ${error.status}).`;
}

export function startRunErrorMessage(error: unknown): string {
  if (!(error instanceof ApiError)) {
    return UNEXPECTED;
  }
  if (error.status === NETWORK_ERROR_STATUS) {
    return UNREACHABLE;
  }
  if (error.status === HTTP_UNPROCESSABLE) {
    return revealInvisible(error.detail);
  }
  return `Could not start the run (HTTP ${error.status}).`;
}
