import type { EventSourceLike } from "@/lib/live-run";

type Listener = (event: MessageEvent<string>) => void;

export class FakeEventSource implements EventSourceLike {
  onerror: ((event: Event) => void) | null = null;
  closed = false;
  readyState = 0;
  private listeners = new Map<string, Listener[]>();

  addEventListener(type: string, listener: Listener): void {
    const existing = this.listeners.get(type) ?? [];
    existing.push(listener);
    this.listeners.set(type, existing);
  }

  emit(type: string, id: number, data: unknown, raw?: string): void {
    const event = new MessageEvent<string>(type, {
      data: raw ?? JSON.stringify(data),
      lastEventId: String(id),
    });
    for (const listener of this.listeners.get(type) ?? []) {
      listener(event);
    }
  }

  fail(readyState = 0): void {
    this.readyState = readyState;
    this.onerror?.(new Event("error"));
  }

  close(): void {
    this.closed = true;
    this.readyState = 2;
  }

  listenerCount(): number {
    return this.listeners.size;
  }
}
