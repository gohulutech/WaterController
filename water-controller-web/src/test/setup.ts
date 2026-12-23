import "@testing-library/jest-dom/vitest";

// jsdom has no ResizeObserver; assistant-ui's size hooks need it.
class ResizeObserverStub {
  observe(): void {}
  unobserve(): void {}
  disconnect(): void {}
}

globalThis.ResizeObserver ??= ResizeObserverStub as unknown as typeof ResizeObserver;
