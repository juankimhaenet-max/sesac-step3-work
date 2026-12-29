import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "해온의 파도편지",
  description: "바닷가 작업실에서 만나는 버추얼 아이돌 해온.",
};

export default function Layout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="ko"><body>{children}</body></html>;
}