import { render } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { AutoRefresh, REFRESH_INTERVAL_MS } from "@/components/auto-refresh";
import { mockRouter } from "@/test/mock-router";

vi.mock("next/navigation", async () => {
  const mocks = await import("@/test/mock-router");
  return mocks.navigationMock;
});

beforeEach(() => {
  vi.useFakeTimers();
  mockRouter.refresh.mockClear();
});

afterEach(() => {
  vi.useRealTimers();
});

test("refreshes the page on each interval while active", () => {
  render(<AutoRefresh active />);
  vi.advanceTimersByTime(REFRESH_INTERVAL_MS * 3);
  expect(mockRouter.refresh).toHaveBeenCalledTimes(3);
});

test("does nothing while inactive", () => {
  render(<AutoRefresh active={false} />);
  vi.advanceTimersByTime(REFRESH_INTERVAL_MS * 3);
  expect(mockRouter.refresh).not.toHaveBeenCalled();
});

test("stops refreshing after unmount", () => {
  const view = render(<AutoRefresh active />);
  view.unmount();
  vi.advanceTimersByTime(REFRESH_INTERVAL_MS * 3);
  expect(mockRouter.refresh).not.toHaveBeenCalled();
});
