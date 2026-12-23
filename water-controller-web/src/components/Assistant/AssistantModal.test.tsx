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
});
