import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { VerdictBadge, VerdictCard } from "./main";

describe("verdict presentation", () => {
  it("renders abstention without fabricating a numeric score", () => {
    render(
      <VerdictCard
        result={{
          verdict: "INSUFFICIENT_EVIDENCE",
          reason: "Missing sources",
          score: null,
          confidence: 0,
          stability: "STABLE",
          gates: { evidence: { status: "fail", reason: "Only one platform" } },
          scores: [],
        }}
      />,
    );
    expect(screen.getByText("INSUFFICIENT EVIDENCE")).toBeInTheDocument();
    expect(screen.getByText("Missing sources")).toBeInTheDocument();
    expect(screen.getByText("—")).toBeInTheDocument();
  });
  it("keeps the verdict distinct from its stability flag", () => {
    render(<VerdictBadge value="GO" />);
    expect(screen.getByText("GO")).toHaveClass("good");
  });
});
