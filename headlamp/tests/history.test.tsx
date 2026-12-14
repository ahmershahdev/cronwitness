import {
  cleanup,
  fireEvent,
  render,
  screen,
  within,
} from "@testing-library/react";
import React from "react";
import { afterEach, expect, test, vi } from "vitest";
import { RunHistory } from "../src/history";
import type { WitnessRun } from "../src/model";

vi.mock("../src/witness", () => ({ Witness: {} }));
vi.mock("../src/routes", () => ({ witnessListUrl: () => "/cronwitness" }));
vi.mock("recharts", () => ({
  CartesianGrid: () => null,
  Line: () => null,
  LineChart: () => null,
  ResponsiveContainer: () => null,
  Tooltip: () => null,
  XAxis: () => null,
  YAxis: () => null,
}));
afterEach(cleanup);

function run(
  id: string,
  verdict: "Confirmed" | "Contradicted",
  rows: number
): WitnessRun {
  return {
    jobUid: id,
    jobName: id,
    startedAt: null,
    finishedAt: "2026-12-13T10:00:00Z",
    kubernetesOutcome: "Complete",
    verdict,
    checks: [
      {
        name: "Rows",
        verdict,
        reason:
          verdict === "Confirmed" ? "Output met the limit" : "Empty export",
        measurements: { rowCount: rows },
      },
    ],
  };
}

test("shows both outcomes and switches the visible check details", () => {
  render(
    <RunHistory
      runs={[
        run("healthy", "Confirmed", 10),
        run("silent-failure", "Contradicted", 0),
      ]}
    />
  );
  const latest = screen.getByRole("region", { name: "Latest recorded run" });
  within(latest).getByText("Complete");
  within(latest).getByText("Contradicted");
  const row = screen.getByRole("row", { name: /silent-failure/ });
  within(row).getByText("Complete");
  within(row).getByText("Contradicted");
  screen.getByRole("heading", { name: "Check details for silent-failure" });
  screen.getByText("Empty export");

  const healthy = screen.getByRole("button", { name: "healthy" });
  fireEvent.click(healthy);
  expect(healthy.getAttribute("aria-pressed")).toBe("true");
  screen.getByRole("heading", { name: "Check details for healthy" });
  screen.getByText("Output met the limit");
});

test("shows an empty state when the Witness has no runs", () => {
  render(<RunHistory runs={[]} />);
  within(screen.getByRole("alert")).getByText("No recorded runs yet.");
  expect(screen.queryByRole("table")).toBeNull();
});
