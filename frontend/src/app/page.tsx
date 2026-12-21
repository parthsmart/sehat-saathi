import Home from "./home/page";
import Landing from "@/components/landing/Landing";

/** On the web the story comes first. The Android build (see next.config.ts) opens straight into the app. */
export default function Root() {
  return process.env.NEXT_PUBLIC_ANDROID === "1" ? <Home /> : <Landing />;
}
