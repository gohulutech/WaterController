import { describe, it, expect } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import AssistantModal from "./AssistantModal";

describe("AssistantModal", () => {
  it("renders the trigger and opens the chat composer", async () => {
    render(<AssistantModal />);

    const trigger = screen.getByLabelText("Open assistant");
    expect(trigger).toBeInTheDocument();

    fireEvent.click(trigger);

    expect(await screen.findByPlaceholderText("Ask about your water consumption…")).toBeInTheDocument();
  });
});
