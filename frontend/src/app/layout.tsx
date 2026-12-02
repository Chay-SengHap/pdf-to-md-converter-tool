import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Pdf2Md — PDF to Markdown",
  description: "Transform your PDFs into editable Markdown. Review, refine, and export your words in a simple document studio.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
