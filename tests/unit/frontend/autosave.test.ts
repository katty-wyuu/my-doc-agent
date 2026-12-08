import { afterEach, describe, expect, it, vi } from "vitest";
import { Autosave } from "../../../frontend/src/autosave";

afterEach(() => vi.useRealTimers());

describe("reliable autosave", () => {
  it("debounces edits and only reports saved after acknowledgement", async () => {
    vi.useFakeTimers();
    const events: string[] = [];
    const save = vi.fn(async () => 2);
    const queue = new Autosave(1, save, (state) => events.push(state));
    queue.update("first");
    queue.update("latest");
    expect(queue.dirty).toBe(true);
    expect(save).not.toHaveBeenCalled();
    await vi.advanceTimersByTimeAsync(700);
    expect(save).toHaveBeenCalledExactlyOnceWith("latest", 1);
    expect(events.at(-1)).toBe("saved");
    expect(queue.dirty).toBe(false);
  });
  it("serializes edits made while saving with the acknowledged version", async () => {
    let finish!: (version: number) => void;
    const save = vi
      .fn()
      .mockImplementationOnce(
        () =>
          new Promise<number>((resolve) => {
            finish = resolve;
          }),
      )
      .mockResolvedValueOnce(3);
    const queue = new Autosave<string>(1, save, () => {});
    queue.update("one");
    const first = queue.flush();
    queue.update("two");
    await queue.flush();
    expect(save).toHaveBeenCalledTimes(1);
    finish(2);
    await first;
    expect(save.mock.calls).toEqual([
      ["one", 1],
      ["two", 2],
    ]);
    expect(queue.currentVersion).toBe(3);
    expect(queue.dirty).toBe(false);
    queue.dispose();
  });
  it("preserves the latest draft after failure and requires explicit retry", async () => {
    const save = vi
      .fn()
      .mockRejectedValueOnce(new Error("offline"))
      .mockResolvedValueOnce(2);
    const queue = new Autosave<string>(1, save, () => {});
    queue.update("one");
    await queue.flush();
    expect(queue.currentState).toBe("error");
    expect(queue.dirty).toBe(true);
    queue.update("newer");
    await queue.flush();
    expect(save).toHaveBeenCalledTimes(1);
    queue.retry();
    await vi.waitFor(() => expect(queue.dirty).toBe(false));
    expect(save).toHaveBeenLastCalledWith("newer", 1);
    queue.dispose();
  });
  it("never retries a version conflict automatically", async () => {
    const save = vi.fn().mockRejectedValue({ status: 409 });
    const queue = new Autosave(1, save, () => {});
    queue.update("draft");
    await queue.flush();
    queue.update("another");
    queue.retry();
    await queue.flush();
    expect(save).toHaveBeenCalledTimes(1);
    expect(queue.currentState).toBe("conflict");
    expect(queue.dirty).toBe(true);
    queue.dispose();
  });
  it("does not notify or send pending edits after disposal", async () => {
    let finish!: (version: number) => void;
    const notify = vi.fn();
    const save = vi.fn(
      () =>
        new Promise<number>((resolve) => {
          finish = resolve;
        }),
    );
    const queue = new Autosave(1, save, notify);
    queue.update("one");
    const work = queue.flush();
    queue.update("two");
    queue.dispose();
    notify.mockClear();
    finish(2);
    await work;
    expect(save).toHaveBeenCalledTimes(1);
    expect(notify).not.toHaveBeenCalled();
  });
});
