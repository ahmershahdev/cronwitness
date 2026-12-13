import { fileURLToPath, URL } from "node:url";
import { defineConfig } from "vitest/config";

export default defineConfig({
  test: {
    environment: "jsdom",
    include: ["tests/*.test.tsx"],
    alias: {
      "@kinvolk/headlamp-plugin/lib/CommonComponents": fileURLToPath(
        new URL("./tests/hostComponents.tsx", import.meta.url)
      ),
    },
  },
});
