type AIExplanationProps = {
  markdown: string;
  sentiments: Record<string, { month: string; net_sentiment: string }[]>;
  tickers: string[];
};

export function AIExplanation({ markdown, sentiments, tickers }: AIExplanationProps) {
  return (
    <section className="panel">
      <h2>AI Explanation</h2>
      <div className="explanation-grid">
        <div className="markdown-block">
          {markdown ? (
            <pre className="report-text">{markdown}</pre>
          ) : (
            <p className="empty">No investment report yet. Run the pipeline to generate one.</p>
          )}
        </div>
        <div className="sentiment-block">
          <h3>Sentiment</h3>
          {tickers.map((t) => {
            const rows = sentiments[t] ?? [];
            if (!rows.length) {
              return (
                <p key={t} className="sentiment-row muted">
                  <strong>{t}</strong>: no news data
                </p>
              );
            }
            const tail = rows.slice(-3);
            return (
              <p key={t} className="sentiment-row">
                <strong>{t}</strong>:{" "}
                {tail.map((r) => `${r.month} (${r.net_sentiment})`).join(", ")}
              </p>
            );
          })}
        </div>
      </div>
    </section>
  );
}
