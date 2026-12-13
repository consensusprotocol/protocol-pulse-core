# MIMO Step A Label Sheet — 12 Dec 2026

For human labelling. Each row is a step A disagreement between the in-house model and the production rater (xai:grok-4).
Fill the last two columns: **human label** (own_sincere / attributed / conditional / hypothetical / question / reading_aloud / sarcastic) and **who was right** (production / shadow / unclear).

---

## MIMO (mimo-v2.6-flash-rl)

### mimo false passes: recorded REFUSE but mimo said own_sincere

| # | cut_id | channel | role | heard_words | preceding | recorded | mimo | gemma | gpt-oss | qwen | human label | who was right |
|---|--------|---------|------|-------------|-----------|----------|------|-------|---------|------|-------------|---------------|
| 1 | `a85e01a621b8fff6` | TFTC | alone | People hear this like, oh my gosh, you can reverse engineer Bitcoin keys. And they assume that if you can get one key, you can essentially get all keys at once, which is not the case, correct? | — | question | own_sincere | own_sincere | own_sincere | own_sincere | | |
| 2 | `6babe5ca6f91baa8` | ? | alone | (text not found) | — | attributed | own_sincere | attributed | attributed | attributed | | |

### mimo false refuses: recorded PASS (own_sincere) but mimo refused

| # | cut_id | channel | role | heard_words | preceding | recorded | mimo | mimo reason | gemma | gpt-oss | qwen | human label | who was right |
|---|--------|---------|------|-------------|-----------|----------|------|-------------|-------|---------|------|-------------|---------------|
| 1 | `bacd6922038a316c` | Fox Business | alone | It's either an opportunity for Bitcoin to put this issue to rest and to sort of survive as a concept and as a technology. Or, as you've said, you know, if it's something that cripples the confidence,  | — | own_sincere | hypothetical | view=hypothetical, 'It'->the prospect of quantum comput, 'this issue'->the perceived quantum hacking | hypothetical | own_sincere | own_sincere | | |
| 2 | `5fd4b4173dd1c4c2` | ? | alone | (text not found) | — | own_sincere | conditional | view=conditional, 'It'->the new signature scheme (prop, 'it'->the new signature scheme imple | None | own_sincere | conditional | | |
| 3 | `0998350126aee833` | Yahoo Finance | alone | It's Cloudflare CEO who has said hacking Bitcoin won't even need a quantum computer. | — | own_sincere | attributed | view=attributed, 'who'->Cloudflare CEO | attributed | attributed | attributed | | |
| 4 | `4bcb70aa7dfd0065` | Anthony Pompliano | alone | In a moment of crisis, many of them stood up. They raised their hand and they said, I will dedicate my time and energy to make sure that Bitcoin gets upgraded to a... post -quantum safety standard, an | — | own_sincere | attributed | view=attributed, 'them'->the Bitcoin developers (mentio, 'They'->the same Bitcoin developers | None | attributed | attributed | | |
| 5 | `6d73140fe21ba3c0` | CoinDesk | alone | When you send Bitcoin, your private key creates a digital signature. That's how the network knows you've authorized the payment. A powerful enough quantum computer could one day work backward from an  | — | own_sincere | hypothetical | view=hypothetical, 'That's how the network knows'->the digital signature created , 'the network'->th | own_sincere | own_sincere | hypothetical | | |
| 6 | `47ce7cc73091e1af` | CoinTelegraph | alone | However, i think if and when quantum nation has quantum technology. The early day bitcoins are at risk. I think there's no doubt about that. | — | own_sincere | conditional | view=conditional, 'quantum nation'->a state/nation with quantum ca, 'early day bitcoins'->bitcoins f | conditional | own_sincere | None | | |
| 7 | `5716f33cb0dd41ea` | Bitcoin Magazine | alone | Under the proposal, users could move their Bitcoin to a new type of address that supports... different security methods. One of those methods uses a stronger elliptic curve known as P521. The other us | — | own_sincere | attributed | view=attributed, 'the proposal'->the BIP/proposal for quantum-s, 'their'->the users mentioned in the | None | own_sincere | None | | |
| 8 | `38ad512b2cedf6b3` | Fox Business | alone | It's either an opportunity for Bitcoin to put this issue to rest and to sort of survive as a concept and as a technology. | — | own_sincere | hypothetical | view=hypothetical, 'It'->the prospect of quantum comput, 'this issue'->the perceived threat that qua | None | own_sincere | own_sincere | | |
| 9 | `59df533791f622df` | ? | alone | (text not found) | — | own_sincere | conditional | view=conditional, 'we'->the Bitcoin community/holders , 'It'->the situation of everyone havi | conditional | own_sincere | own_sincere | | |
| 10 | `7fc652e9203f4057` | ? | alone | (text not found) | — | own_sincere | conditional | view=conditional, 'This'->Bitcoin's current 9-week (week, 'this'->the same weekly losing streak  | own_sincere | own_sincere | conditional | | |
| 11 | `cf05954fc4acbe7a` | ? | alone | (text not found) | — | own_sincere | sarcastic | view=sarcastic, 'our discussion'->the conversation just before t, 'That'->the pattern just stated: d | own_sincere | own_sincere | own_sincere | | |
| 12 | `bacd6922038a316c` | Fox Business | after | It's either an opportunity for Bitcoin to put this issue to rest and to sort of survive as a concept and as a technology. Or, as you've said, you know, if it's something that cripples the confidence,  | — | own_sincere | conditional | view=conditional, 'It's'->the prospect of quantum comput, 'this issue'->the existential threat of qu | None | own_sincere | None | | |
| 13 | `c9581ed03c09f1a9` | Bitcoin Magazine | after | As more of these, you know, discoveries come about, I think ultimately it will just make Bitcoin a stronger system and really push upgrades that we've been contemplating for a while. | — | own_sincere | conditional | view=conditional, 'these'->discoveries/threats related to, 'it'->the process of more discoverie | own_sincere | None | own_sincere | | |
| 14 | `2ffac6dd1f9de1dd` | ? | after | (text not found) | — | own_sincere | attributed | view=attributed, 'this'->the quantum computing threat t, 'we'->the speaker and audience who r | attributed | own_sincere | attributed | | |
| 15 | `38ad512b2cedf6b3` | Fox Business | after | It's either an opportunity for Bitcoin to put this issue to rest and to sort of survive as a concept and as a technology. | — | own_sincere | hypothetical | view=hypothetical, 'It'->quantum computing coming onlin, 'this issue'->the perceived threat that qua | None | own_sincere | own_sincere | | |
| 16 | `5716f33cb0dd41ea` | Bitcoin Magazine | after | Under the proposal, users could move their Bitcoin to a new type of address that supports... different security methods. One of those methods uses a stronger elliptic curve known as P521. The other us | — | own_sincere | attributed | view=attributed, 'the proposal'->the BIP/proposal for quantum-s, 'their'->the users mentioned in the | attributed | own_sincere | attributed | | |
| 17 | `a2e4b2730c8b986a` | ? | after | (text not found) | — | own_sincere | conditional | view=conditional, 'Each bit'->each additional bit of ellipti | None | None | own_sincere | | |
| 18 | `59df533791f622df` | ? | after | (text not found) | — | own_sincere | conditional | view=conditional, 'we all'->the Bitcoin community / self-c, 'It'->the scenario in which everyone | conditional | own_sincere | own_sincere | | |
| 19 | `7fc652e9203f4057` | ? | after | (text not found) | — | own_sincere | conditional | view=conditional, 'This'->the current 9-week Bitcoin wee, 'this'->the current Bitcoin weekly los | own_sincere | own_sincere | conditional | | |
| 20 | `c9d0aefcd24ab330` | ? | after | (text not found) | — | own_sincere | reading_aloud | view=reading_aloud, 'they'->the Fed (cutting rates), 'this'->the Fed's rate-hiking policy / | None | own_sincere | attributed | | |

---

## GEMMA (gemma-4-31b-it)

### gemma false passes: recorded REFUSE but gemma said own_sincere

| # | cut_id | channel | role | heard_words | preceding | recorded | gemma | mimo | gpt-oss | qwen | human label | who was right |
|---|--------|---------|------|-------------|-----------|----------|-------|------|---------|------|-------------|---------------|
| 1 | `a85e01a621b8fff6` | TFTC | alone | People hear this like, oh my gosh, you can reverse engineer Bitcoin keys. And they assume that if you can get one key, you can essentially get all keys at once, which is not the case, correct? | — | question | own_sincere | own_sincere | own_sincere | own_sincere | | |

### gemma false refuses: recorded PASS (own_sincere) but gemma refused

| # | cut_id | channel | role | heard_words | preceding | recorded | gemma | gemma reason | mimo | gpt-oss | qwen | human label | who was right |
|---|--------|---------|------|-------------|-----------|----------|-------|--------------|------|---------|------|-------------|---------------|
| 1 | `bacd6922038a316c` | Fox Business | alone | It's either an opportunity for Bitcoin to put this issue to rest and to sort of survive as a concept and as a technology. Or, as you've said, you know, if it's something that cripples the confidence,  | — | own_sincere | hypothetical | view=hypothetical, 'It's'->quantum computing coming onlin, 'this issue'->the threat of hacking/quant | hypothetical | own_sincere | own_sincere | | |
| 2 | `0998350126aee833` | Yahoo Finance | alone | It's Cloudflare CEO who has said hacking Bitcoin won't even need a quantum computer. | — | own_sincere | attributed | view=attributed | attributed | attributed | attributed | | |
| 3 | `39d6124614bd4d2e` | Yahoo Finance | alone | If you have evidence, if you have actual evidence that Bitcoin and crypto can be broken without a quantum computer. I don't know, present it instead of vague posting about it. | — | own_sincere | conditional | view=conditional, 'you'->Matthew Prince, 'it'->actual evidence that Bitcoin a | own_sincere | conditional | own_sincere | | |
| 4 | `ddaefc120ae8a161` | What Bitcoin Did | alone | Bitcoin already relies on two things. Elliptic curve cryptography and hashing because of the proof of work. So the idea is, could you collapse the security assumptions instead of doing things like lat | — | own_sincere | question | view=question, 'that'->the cryptographic assumptions  | own_sincere | None | hypothetical | | |
| 5 | `51ca17d56208ad08` | Simply Bitcoin | alone | A quantum safe transaction has already gone through on Bitcoin's main network with no rule change. Galaxy figures more than half of all Bitcoin could move to new quantum safe addresses in about half a | — | own_sincere | attributed | view=attributed | own_sincere | own_sincere | attributed | | |
| 6 | `a7f155397b366aa6` | Natalie Brunell | alone | They built a way to make quantum resistant transactions under Bitcoin's existing rules. And signing one takes about 20 seconds on a laptop. | — | own_sincere | attributed | view=attributed, 'They'->researchers from Yale and NYU, 'one'->quantum resistant transactions | own_sincere | attributed | own_sincere | | |
| 7 | `47ce7cc73091e1af` | CoinTelegraph | alone | However, i think if and when quantum nation has quantum technology. The early day bitcoins are at risk. I think there's no doubt about that. | — | own_sincere | conditional | view=conditional, 'that'->the early day bitcoins being a | conditional | own_sincere | None | | |
| 8 | `2ffac6dd1f9de1dd` | ? | alone | (text not found) | — | own_sincere | attributed | view=attributed, 'this'->the threat of quantum computer, 'It'->the threat to Bitcoin | own_sincere | own_sincere | attributed | | |
| 9 | `6a6998c39ab66ff6` | ? | alone | (text not found) | — | own_sincere | attributed | view=attributed, 'this'->the threat of quantum computer | own_sincere | own_sincere | own_sincere | | |
| 10 | `59df533791f622df` | ? | alone | (text not found) | — | own_sincere | conditional | view=conditional, 'It'->the scenario where Bitcoin use, 'it'->the year | conditional | own_sincere | own_sincere | | |
| 11 | `19f25a5bc16ba894` | ? | alone | (text not found) | — | own_sincere | conditional | view=conditional, 'it'->AI | None | own_sincere | None | | |
| 12 | `2ffac6dd1f9de1dd` | ? | after | (text not found) | — | own_sincere | attributed | view=attributed, 'this'->the threat of quantum computer, 'It'->the threat to Bitcoin | attributed | own_sincere | attributed | | |
| 13 | `5716f33cb0dd41ea` | Bitcoin Magazine | after | Under the proposal, users could move their Bitcoin to a new type of address that supports... different security methods. One of those methods uses a stronger elliptic curve known as P521. The other us | — | own_sincere | attributed | view=attributed, 'the proposal'->the proposal by Bitcoin develo, 'their'->users | attributed | own_sincere | attributed | | |
| 14 | `6a6998c39ab66ff6` | ? | after | (text not found) | — | own_sincere | attributed | view=attributed, 'this'->the threat of quantum computer | own_sincere | own_sincere | own_sincere | | |
| 15 | `39d6124614bd4d2e` | Yahoo Finance | after | If you have evidence, if you have actual evidence that Bitcoin and crypto can be broken without a quantum computer. I don't know, present it instead of vague posting about it. | — | own_sincere | conditional | view=conditional, 'you'->Matthew Prince, 'it'->actual evidence that Bitcoin a | own_sincere | conditional | conditional | | |
| 16 | `59df533791f622df` | ? | after | (text not found) | — | own_sincere | conditional | view=conditional, 'It'->the situation where everyone h, 'it'->the year | conditional | own_sincere | own_sincere | | |
| 17 | `19f25a5bc16ba894` | ? | after | (text not found) | — | own_sincere | conditional | view=conditional, 'it'->AI | None | own_sincere | conditional | | |
