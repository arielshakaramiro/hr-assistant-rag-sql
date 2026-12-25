/** Reveals text word by word out of a blur. Screen readers get the sentence once. */
export function BlurText({ text, accent = 0, delay = 0 }: { text: string; accent?: number; delay?: number }) {
  const words = text.split(" ");
  return (
    <>
      <span className="sr-only">{text}</span>
      <span aria-hidden="true">
        {words.map((word, i) => (
          <span key={i}>
            <span
              className={`blur-word${i >= words.length - accent ? " accent" : ""}`}
              style={{ animationDelay: `${delay + i * 0.09}s` }}
            >
              {word}
            </span>{" "}
          </span>
        ))}
      </span>
    </>
  );
}
