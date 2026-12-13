import React from "react";
import type { PropsWithChildren } from "react";

export function SectionBox({
  title,
  children,
}: PropsWithChildren<{ title: string }>) {
  return (
    <section>
      <h2>{title}</h2>
      {children}
    </section>
  );
}
