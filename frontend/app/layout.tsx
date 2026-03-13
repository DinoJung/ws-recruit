import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "AI 자소서 에이전트",
  description: "3C4P 방법론 기반 맞춤형 자소서 생성",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="ko">
      <body>{children}</body>
    </html>
  );
}
