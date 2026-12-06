import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "KagazMitra — AI Paperwork, GST & Legal Compliance Specialist",
  description: "Verify documents, audit GST bills, and decode agreements with proof-backed AI.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
