export type SaveState = "saved" | "pending" | "saving" | "error" | "conflict";

/** Serializes writes. A newer draft never gets cleared by an older response. */
export class Autosave<T> {
  private pending: T | undefined;
  private timer: ReturnType<typeof setTimeout> | undefined;
  private running = false;
  private stopped = false;
  private blocked = false;
  private state: SaveState = "saved";
  constructor(
    private version: number,
    private save: (value: T, version: number) => Promise<number>,
    private notify: (state: SaveState, error?: unknown) => void,
    private delay = 700,
  ) {}

  get dirty() {
    return (
      this.pending !== undefined ||
      this.running ||
      this.state === "error" ||
      this.state === "conflict"
    );
  }
  get currentVersion() {
    return this.version;
  }
  get currentState() {
    return this.state;
  }
  private change(state: SaveState, error?: unknown) {
    this.state = state;
    if (!this.stopped) this.notify(state, error);
  }
  update(value: T) {
    this.pending = value;
    clearTimeout(this.timer);
    if (this.blocked) return;
    this.change(this.running ? "saving" : "pending");
    this.timer = setTimeout(() => {
      void this.flush();
    }, this.delay);
  }
  async flush() {
    clearTimeout(this.timer);
    if (
      this.running ||
      this.pending === undefined ||
      this.stopped ||
      this.blocked
    )
      return;
    this.running = true;
    const value = this.pending;
    this.pending = undefined;
    this.change("saving");
    try {
      this.version = await this.save(value, this.version);
      this.running = false;
      if (this.stopped) return;
      if (this.pending !== undefined) await this.flush();
      else this.change("saved");
    } catch (error) {
      this.running = false;
      if (this.pending === undefined) this.pending = value;
      this.blocked = true;
      this.change(
        typeof error === "object" &&
          error !== null &&
          "status" in error &&
          error.status === 409
          ? "conflict"
          : "error",
        error,
      );
    }
  }
  retry() {
    if (this.state === "conflict") return;
    this.blocked = false;
    void this.flush();
  }
  dispose() {
    this.stopped = true;
    clearTimeout(this.timer);
  }
}
