import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import AssistantModal from "./AssistantModal";

describe("AssistantModal", () => {
  beforeEach(() => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({ ok: true, json: async () => [] } as Response),
    );
  });

  it("renders the trigger and opens the chat composer", async () => {
    render(<AssistantModal />);

    const trigger = screen.getByLabelText("Open assistant");
    expect(trigger).toBeInTheDocument();

    fireEvent.click(trigger);

    expect(await screen.findByPlaceholderText("Ask about your water consumption…")).toBeInTheDocument();
  });

  it("works without crypto.randomUUID (non-secure contexts)", () => {
    const original = Object.getOwnPropertyDescriptor(crypto, "randomUUID");
    Object.defineProperty(crypto, "randomUUID", { value: undefined, configurable: true });
    try {
      sessionStorage.clear();
      render(<AssistantModal />);
      expect(screen.getByLabelText("Open assistant")).toBeInTheDocument();
    } finally {
      if (original) Object.defineProperty(crypto, "randomUUID", original);
    }
  });
});
