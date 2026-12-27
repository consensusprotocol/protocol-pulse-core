# News, article and search pages: what the design does with stored text

The design changes no article. These rules apply only when a page is drawn.

| Stored text | On the page |
|---|---|
| The article's title again as `<h1>` in the text | `<h2>`: the page's own title is the only `<h1>` |
| Labels of the writing template, such as `[HOOK]`, `[FACTS]`, `[ANALYSIS — paragraph 1]`, `[BITCOIN LENS — only if natural, otherwise skip]`, `[CLOSE]` | Left out, with the empty paragraph they leave behind. Any other word in square brackets stays |
| A description that only repeats the headline (134 articles, all without a summary) | The first paragraph of the text, for search engines and shared links |

**For the owner** (copy of the database of 27 December 2026, 4,305 published articles):

- 18 articles between 4 November and 14 December carry labels of the writing template: 3388, 3414, 3417, 3418, 3419, 3435, 3441, 3463,
  3482, 3882, 3941, 3965, 4013, 4024, 4104, 4216, 4317, 4342. The new pages hide them. The texts themselves, and the prompt that lets
  them through, still need a correction: feeds, newsletters and the old pages show them.
- Two articles were published with gaps that nobody filled: number 3374 ("currently recorded at [ACTUAL LAST VERIFIED PRICE]", also date,
  hashrate and difficulty) and number 3367 (its sources are "[Data Provider]" and "[Industry Analysis Firm]"). Suggestion: withdraw both.
  The design does not hide them, because which article is public is an editorial decision.
- Number 3400 uses `[…]` around its subheadings. They are left as they are.
