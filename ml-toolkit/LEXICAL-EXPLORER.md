# Lexical explorer

Generate a saved comparison JSON with a positive cutoff and per-query
`id,text,language,kind,gold,modes` entries. Each `modes` map contains
`word` and `char3` ranked ID and score arrays of equal length.

    python lexical_explorer.py comparison.json explorer.html

Open the local HTML file. Filter the results by language, query category,
or outcome. Counts above the table stay tied to the complete capture;
the row counter shows how many cases are visible. Green candidates match
the gold IDs; amber indicates missed or unsupported evidence. Scores are
raw lexical scores, not probabilities. The document is standalone,
responsive, and uses no third-party assets or network requests.
