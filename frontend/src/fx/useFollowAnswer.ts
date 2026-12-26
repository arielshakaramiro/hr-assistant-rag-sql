import { useCallback, useEffect, useRef } from "react";

// How close to the bottom (px) still counts as "reading the latest answer".
const NEAR_END = 120;

/**
 * Keeps the newest answer in view while the thread grows. The page itself scrolls, so this
 * watches the thread's height. Scrolling up pauses following; `follow()` resumes it.
 */
export function useFollowAnswer() {
  const threadRef = useRef<HTMLDivElement>(null);
  const following = useRef(false);

  useEffect(() => {
    const thread = threadRef.current;
    if (!thread) return;
    const page = document.documentElement;
    let lastY = window.scrollY;
    const onScroll = () => {
      const atEnd = window.innerHeight + window.scrollY >= page.scrollHeight - NEAR_END;
      if (atEnd) following.current = true;
      else if (window.scrollY < lastY) following.current = false;
      lastY = window.scrollY;
    };
    const observer = new ResizeObserver(() => {
      if (following.current && !thread.classList.contains("empty")) {
        window.scrollTo({ top: page.scrollHeight, behavior: "instant" });
      }
    });
    observer.observe(thread);
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => {
      observer.disconnect();
      window.removeEventListener("scroll", onScroll);
    };
  }, []);

  const follow = useCallback(() => {
    following.current = true;
  }, []);

  return { threadRef, follow };
}
