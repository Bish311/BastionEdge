import { ApiError, UNREACHABLE_DIGEST } from "@/lib/api-client";
import { revealInvisible } from "@/lib/invisible";

const HTTP_CONFLICT = 409;
const HTTP_TOO_LARGE = 413;
const HTTP_UNSUPPORTED = 415;
const HTTP_UNPROCESSABLE = 422;
const NETWORK_ERROR_STATUS = 0;
const UNREACHABLE = "Could not reach the BastionEdge API.";
const UNEXPECTED = "Unexpected error.";
const GENERIC_PAGE_ERROR = "Something went wrong loading this page.";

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

export function startSuiteErrorMessage(error: unknown): string {
  const status =
    error instanceof ApiError ? error.status : NETWORK_ERROR_STATUS;
  if (status === HTTP_CONFLICT) {
    return "A benchmark suite is already running.";
  }
  if (status === NETWORK_ERROR_STATUS) {
    return UNREACHABLE;
  }
  return `Could not start the suite (HTTP ${status}).`;
}

export function pageErrorMessage(error: Error & { digest?: string }): string {
  if (error.digest === UNREACHABLE_DIGEST) {
    return UNREACHABLE;
  }
  return GENERIC_PAGE_ERROR;
}
