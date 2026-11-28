import { notFound } from "next/navigation";
import { ApiError } from "@/lib/api-client";

const CLIENT_ERROR_STATUSES = [404, 422];

export async function orNotFound<T>(load: Promise<T>): Promise<T> {
  try {
    return await load;
  } catch (error) {
    if (
      error instanceof ApiError &&
      CLIENT_ERROR_STATUSES.includes(error.status)
    ) {
      notFound();
    }
    throw error;
  }
}
