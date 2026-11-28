import { http, HttpResponse } from "msw";
import { apiBaseUrl } from "@/lib/api-client";
import { server } from "@/test/msw-server";

const HTTP_ACCEPTED = 202;

export function recordPosts(path: string, reply: unknown): unknown[] {
  const bodies: unknown[] = [];
  server.use(
    http.post(`${apiBaseUrl()}${path}`, async ({ request }) => {
      bodies.push(await request.json());
      return HttpResponse.json(reply as Record<string, unknown>, {
        status: HTTP_ACCEPTED,
      });
    }),
  );
  return bodies;
}
