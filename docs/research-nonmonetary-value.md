# お金にならない価値 フレームワーク調査 (2026-12-24)

> 作る前 (2026-12-24) の調査。bestnext が採った判定は [docs/design.md](design.md)。

作る前に考えた台帳の「お金にならない価値」欄を固めるための一次資料調査。
既存の `research-frameworks.md` は優先順位づけ・判断ロジックを対象にしたもので、本ファイルは対象が異なる —
**権威・評判・信頼 / 学び・能力 / 人のつながり / 選択肢・将来の機会 / 資産の積み上げ** という「お金にならない価値」そのものを
検出・測定・比較するフレームワークを扱う。

出典は実際にWeb検索・WebFetchで確認したものだけを載せる。確認できなかった部分は「未確認」と明記し、数値や原典情報を捏造しない。

---

## 1. 各フレームワーク

### 1.1 バランス・スコアカード (Balanced Scorecard)

| 項目 | 内容 |
|---|---|
| 軸・式 | 式ではなく4視点のフレーム: 財務 / 顧客 / 内部プロセス / **学習と成長**。学習と成長の視点は「どう学び続け、価値を作り、革新するか」を問う。**先行指標 (leading indicator、将来の財務成果を生む"ドライバー")** と **遅行指標 (lagging indicator、結果指標)** を区別し、両方をバランスさせる設計 |
| 原典 | Robert S. Kaplan & David P. Norton, "The Balanced Scorecard — Measures that Drive Performance", *Harvard Business Review*, 1992。続編 "Putting the Balanced Scorecard to Work", *HBR*, 1993。書籍 *The Balanced Scorecard: Translating Strategy into Action*, Harvard Business School Press, 1996 (確認済み) |
| 強み | 財務以外 (学び・プロセス・顧客) を正式な「視点」として財務と並列に置き、**先行/遅行の区別を明示する**発想が本調査の問題意識と一致 |
| 弱み | 原典の「学習と成長」指標は従業員満足・定着・情報システムが中心で、個人事業者の「権威・OSS・登壇」のような対外的価値は想定外。leading/lagging という用語の初出箇所 (1992年論文かその後の拡張か) は未確認 |
| 個人事業者ツールへの組込み | 手入力寄り。「学び・能力」欄に「今期伸びた能力」を自己申告し、他の案件がそれをどう前進させるかを紐づけるのは可能。自動で取れる先行指標は少ない |
| 台帳の欄への対応案 | 「学び・能力」欄にそのまま対応。加えて **先行指標/遅行指標の区別そのものを台帳に新しい列として足す価値がある** (例: 商業出版の先行指標=編集者からの打診数・遅行指標=実売数) |

### 1.2 知的資本 (Intellectual Capital / Skandia Navigator)

| 項目 | 内容 |
|---|---|
| 軸・式 | 知的資本 = **人的資本** (Human Capital、個人の知識・スキル) + **構造的資本** (Structural Capital、組織・個人に残る仕組み・プロセス・ストック)。Skandia Navigator は5つの焦点領域 (Financial / Customer / Process / Renewal and Development / Human) で可視化する。式ではなく分類・可視化のフレームワーク |
| 原典 | Leif Edvinsson & Michael S. Malone, *Intellectual Capital: Realizing Your Company's True Value by Finding Its Hidden Brainpower*, HarperBusiness, 1997 (確認済み)。Edvinsson は1991年にスウェーデンの Skandia 社で世界初の「知的資本ディレクター」に就任 (確認済み)。「人的資本+構造的資本」の厳密な原文定式箇所、関係資本/顧客資本を独立3分類として明記した一次箇所は未確認 (Skandia Navigatorの中では Customer focus として現れる形) |
| 強み | 「お金にならない価値」を会計外のバランスシートとして体系立てて可視化しようとした先駆け。Renewal and Development focus (将来への投資・更新力) は「選択肢・将来の機会」と重なる |
| 弱み | 企業 (特に大企業) の組織資本・顧客基盤を測る設計で、個人一人の「人的資本」との境界があいまい。具体的な測定指標 (式) は原典から確認できず、概念的な分類にとどまる |
| 個人事業者ツールへの組込み | 手入力中心。「構造的資本」= 書いた記事・OSS・テンプレ等の再利用可能なストックは自動カウント可能 (記事本数、repo数等) だが、価値の重み付けは手動判断が必要 |
| 台帳の欄への対応案 | 1つの欄に収まらない広さを持つ。人的資本→「学び・能力」、構造的資本 (再利用できる仕組み・コード・記事ストック)→「資産の積み上げ」、顧客/関係焦点→「人のつながり」に3分割して対応させるのが妥当 |

### 1.3 キャリア・キャピタル (Career Capital, Cal Newport)

| 項目 | 内容 |
|---|---|
| 軸・式 | 式なし。希少で価値あるスキル (rare and valuable skills) の蓄積を career capital と呼び、これをレバーにして自律性・裁量・意味ある仕事と交換する。「スキル優先 (craftsman mindset)」が「好き優先 (passion mindset)」に勝るという主張 |
| 原典 | Cal Newport, *So Good They Can't Ignore You: Why Skills Trump Passion in the Quest for Work You Love*, 2012 (出版社等の細部は未確認) |
| 強み | 「権威・評判は積み重ねで手に入る」という本調査の前提と一致。「この仕事は次に何に効くスキルを作るか」を問う発想 |
| 弱み | 測定法・指標を一切提供しない自己啓発書。判定基準は内省任せ |
| 個人事業者ツールへの組込み | 手入力中心 (「この仕事で身につく/証明されるスキル」を1行自己申告)。自動化できる代理指標はほぼ無い |
| 台帳の欄への対応案 | 「学び・能力」欄にそのまま対応。バランス・スコアカードの「学習と成長」視点と同じ欄を補強する関係 |

### 1.4 ブランド・エクイティ (Brand Equity, Aaker / Keller)

| 項目 | 内容 |
|---|---|
| 軸・式 | Aaker (1991): brand equity = brand loyalty / brand awareness / perceived quality / brand associations / proprietary assets の5資産 (さらに細分した測定指標群)。Keller の CBBE モデル (1993): salience → performance/imagery → judgments/feelings → resonance という段階的ピラミッドで、頂点が brand resonance |
| 原典 | David A. Aaker, *Managing Brand Equity*, Free Press, 1991-09-09 (確認済み)。Kevin Lane Keller, "Conceptualizing, Measuring, and Managing Customer-Based Brand Equity," *Journal of Marketing*, 1993 (確認済み)。2001年のMSIピラミッド論文の詳細、Aaker *Building Strong Brands* (1996) との関係は未確認 |
| 強み | 定量指標 (awareness調査・NPS・指名検索数等) に落とせる語彙を提供する |
| 弱み | 企業の大規模消費者調査が前提で個人事業者には重い。brand associations等は定性的で数値化しにくい |
| 個人事業者ツールへの組込み | 一部自動: **指名検索数 (GSC)・被リンク数・フォロワー数・レビュー評価**は自動/半自動で取れる。印象面 (associations) は手入力 |
| 台帳の欄への対応案 | 「権威・評判・信頼」欄の理論的裏付け。先行指標の具体例 (指名検索数・被リンク数・レビュー評価・フォロワー数) をこの欄の測り方として使える |

### 1.5 社会関係資本 (Social Capital, Granovetter / Putnam / Bourdieu)

| 項目 | 内容 |
|---|---|
| 軸・式 | 式はなく定性モデル。Granovetter (1973): 弱い紐帯 (weak ties) が新しい情報・機会の伝播に強いという命題 ("The Strength of Weak Ties")。Putnam (2000): 結束型 (bonding、内向き・同質な関係) と橋渡し型 (bridging、外向き・多様な関係) の2分類。Bourdieu (1986): 資本を経済資本/文化資本/社会関係資本の3形態に分け、社会関係資本は持続的なネットワーク保有から生じ他の資本に転換可能とする |
| 原典 | Mark Granovetter, "The Strength of Weak Ties," *American Journal of Sociology*, Vol.78 No.6, pp.1360-1380, 1973-05 (確認済み)。Robert D. Putnam, *Bowling Alone: The Collapse and Revival of American Community*, 2000 (確認済み)。Pierre Bourdieu, "The Forms of Capital" (in *Handbook of Theory and Research for the Sociology of Education*), 1986 (確認済み) |
| 強み | 「新しい機会は遠い知人から来る」という理論的裏付けがあり、登壇依頼・取材・受託の経路を説明できる。bonding/bridging の区別は「濃い関係」と「広く浅い関係」を分けて数える発想を提供する |
| 弱み | いずれも記述的な社会学理論で、優先順位の式や算出法そのものは提供しない |
| 個人事業者ツールへの組込み | 一部自動: 新規フォロー/フォロワー増・登壇依頼件数・問い合わせ件数はログ化できる。濃い関係の中身は手入力 |
| 台帳の欄への対応案 | 「人のつながり」欄の理論的裏付け。bonding/bridgingの区別を取り入れて「濃い関係」と「広い関係 (機会の入口)」に細分する案もあるが、既存5欄のままでも収まる |

### 1.6 リアルオプション / オプショナリティ (Taleb) と luck surface area

| 項目 | 内容 |
|---|---|
| 軸・式 | Taleb の optionality は「上振れが開き下振れが限定される非対称な選択肢を多く持つこと」という定性概念 (式なし)。不確実性 (volatility) が増すほど価値も増すと説く。**luck surface area** は明示式を持つ: `L = D × T` (L=Luck、D=Doing=情熱を持って行動する度合い、T=Telling=それが伝わる人数) |
| 原典 | Nassim Nicholas Taleb, *Antifragile: Things That Gain from Disorder*, Random House, 2012 (書籍の存在・optionalityが中心概念であることは確認済み、本文該当ページの厳密引用は未確認)。luck surface area: Jason Roberts, "Increasing Your Luck Surface Area", codusoperandi.com, 2010年 (WebFetchで本文・著者・年・式を直接確認済み) |
| 強み | optionality = 「今決めずに選択肢を保持する価値」を上振れの非対称性に絞って説明する。luck surface area は「発信量×伝わった人数」という2変数だけの式で、OSS公開・登壇・記事執筆のような「今は金にならないが機会を広げる活動」の説明に直結しやすい |
| 弱み | どちらも検証可能な定量測定法を伴わない (D・Tとも単位が比喩的)。luck surface area は査読のない個人ブログ発の概念 |
| 個人事業者ツールへの組込み | 一部自動: Tの代理指標 (記事PV・フォロワー数・被引用数) は既存のGA4/GSC数字を流用できる。D (やったか) は手入力。optionality自体は数値化せず「この仕事は将来の選択肢を増やすか (yes/no+1行理由)」の定性タグとして手入力するのが現実的 |
| 台帳の欄への対応案 | 「選択肢・将来の機会」欄に直接対応。luck surface area の T は「権威・評判・信頼」欄の先行指標にもなるため2欄にまたがる。新欄は不要で、既存欄の測り方の具体例として D×T の発想を採用する案 |

### 1.7 SROI (Social Return on Investment) とロジックモデル

| 項目 | 内容 |
|---|---|
| 軸・式 | SROI比率 = 社会的価値の貨幣換算額 ÷ 投入コスト (例: 1:4 なら投資1に対し社会的価値4)。土台は**ロジックモデル**: Inputs (資源) → Outputs (活動・参加) → Outcomes (変化) → Impact (長期的インパクト) の連鎖で、一部を金銭換算する |
| 原典 | SROI手法: Roberts Enterprise Development Fund (REDF、サンフランシスコ) が2000年に最初に文書化。2002年 Hewlett Foundation Blended Value Project、2009年に英国政府 (Cabinet Office) 支援で正式改訂 (Wikipedia記事で確認、公式ガイド原文は未確認)。ロジックモデルの Inputs/Outputs/Outcomes/Impact 標準形式: W.K. Kellogg Foundation, *Logic Model Development Guide*, Battle Creek, Michigan, 2004年 (複数の転載PDFで出版年・発行元を確認) |
| 強み | 「本の執筆」「登壇」のような非収益活動を、Output (読者数) → Outcome (読者の行動変化・権威獲得) → Impact (事業への波及) という**追跡可能な連鎖**として言語化できる |
| 弱み | 正式なSROI計算 (金銭換算・割引率・寄与度調整) は重く、個人が毎日回すには過剰。1つの比率に潰す設計思想は、「お金と合算しない」方針 (お金にならない価値を点数に足さない判定、docs/design.md) と相性が悪い |
| 個人事業者ツールへの組込み | 手入力中心: Outputは既存自動指標 (GA4・販売の数字) を流用可。Outcome (取材依頼・登壇オファー) は手入力ログ。Impactは週1の振り返りで手評価 |
| 台帳の欄への対応案 | SROI比率そのものは不採用 (合算しない方針と矛盾)。**Output→Outcome→Impactの3段を「お金にならない価値」欄の記入テンプレートの構造として流用する**案 (新欄ではなく書き方のフォーマット) |

### 1.8 Personal Balance Sheet とポートフォリオ・キャリア (Charles Handy)

| 項目 | 内容 |
|---|---|
| 軸・式 | Personal Balance Sheet: 資産 (預金・不動産・投資・「人的資本=将来の稼ぐ力の現在価値」) − 負債 = 純資産、という企業会計の比喩。人的資本部分の推計式は論者により不統一で標準式なし。ポートフォリオ・キャリア: 単一雇用主でなく複数の「顧客・活動の組み合わせ」で収入と時間を構成する概念モデル (式なし) |
| 原典 | ポートフォリオ・キャリア: Charles Handy, *The Age of Unreason*, Business Books, 1989年 (複数メディア記事・訃報記事で「1980年代に造語・同書で提唱」と確認。本文該当章は未確認)。Personal Balance Sheet: 特定の提唱者・原典を確認できず。金融機関の顧客向けコラム等で使われる一般的な比喩。Gary Becker, *Human Capital*, 1964年の人的資本論への遡及可能性はあるが本調査では**未確認** |
| 強み | ポートフォリオ・キャリアは「本業・サイト運営・受託・登壇・執筆」を並行する個人事業者の構造を説明する語彙として本調査の問題意識と相性が良い。Personal Balance Sheetは「権威・学び・つながりも将来キャッシュフローを生む資産」という直感を会計の言葉で言い換えられる |
| 弱み | どちらも測定手法を提供しない (語彙・比喩止まり)。Personal Balance Sheetは出典が弱く、確立した引用としては扱えない |
| 個人事業者ツールへの組込み | ポートフォリオ・キャリアは台帳の「領域」区分 (本/サイト/プロダクト/発信/仕事・講座/道具・研究) の思想的裏付けとして、既に台帳の構造に体現済みで追加の入力は不要。Personal Balance Sheetは「資産の積み上げ」欄の説明に使えるが測定式は提供しない |
| 台帳の欄への対応案 | ポートフォリオ・キャリアは新欄を要求せず、台帳の「領域」軸の背景説明として引用可。Personal Balance Sheetは出典が弱いため強い引用は避け、「未確認」付きで触れる程度にとどめる |

---

## 2. 横断まとめ (台帳の5欄への対応表)

| 台帳の欄 | 対応するフレームワーク | 測り方の具体例 (先行指標寄り) | 手入力/自動 |
|---|---|---|---|
| 権威・評判・信頼 | ブランド・エクイティ (Aaker/Keller)、knowledge capital の Customer focus、luck surface area の T | 出版社・編集者からの問い合わせ数、登壇依頼数、取材依頼数、指名検索数 (GSC)、被リンク数、レビュー評価、フォロワー数 | 一部自動 (GSC・SNS API)。問い合わせ・依頼件数は手入力ログ |
| 学び・能力 | バランス・スコアカード (学習と成長の視点)、キャリア・キャピタル (Newport)、知的資本の人的資本 | 今期身についた/証明されたスキルの自己申告1行、編集者・読者からのフィードバックで裏付けが取れた改善点 | 手入力中心 |
| 人のつながり | 社会関係資本 (Granovetter/Putnam/Bourdieu) | 新規フォロー/フォロワー増、初対面からの問い合わせ・取材 (bridging)、既存の相互関係の深まり (bonding) | 一部自動 (フォロワー数)、中身は手入力 |
| 選択肢・将来の機会 | リアルオプション/オプショナリティ (Taleb)、luck surface area、知的資本の Renewal and Development focus | この仕事は将来どの選択肢を増やすか (yes/no+1行理由)、D×T (発信量×伝わった人数) の記録 | 手入力 (理由) + 一部自動 (PV等) |
| 資産の積み上げ | 知的資本の構造的資本、Personal Balance Sheet、SROIのOutput蓄積 | 公開記事・OSS repo・テンプレ・ノウハウ文書の本数、再利用された回数 | 自動カウント可 (記事数・repo数)、重み付けは手入力 |

共通して言えること: **測定式を持つのは luck surface area (L=D×T) だけ**で、他は分類・語彙・段階モデルにとどまる。本調査の対象フレームワークは「お金にならない価値をどう名付け、どう分けるか」の参考にはなるが、1つの数字に潰す式を提供するものはほぼ無い (SROIだけが貨幣換算の式を持つが、作る前に決めていた「合算しない」方針とは逆行する)。

---

## 3. 台帳への組み込み案

### 3.1 欄の分け方

今回の調査結果は、台帳の「お金にならない価値」欄をすでにある5分類 **(権威・評判・信頼 / 学び・能力 / 人のつながり / 選択肢・将来の機会 / 資産の積み上げ)** のまま維持することを支持する。知的資本論のように3分類 (人的/構造的/関係) にまとめる案もあるが、5分類の方が個人事業者の実感 (「この仕事は権威になるが学びにはならない」等) に近く、知的資本の3分類はこの5分類に写像できる (1.2の表参照)。

### 3.2 各欄の測り方 (先行指標の例、2.の表の再掲+運用ルール)

- 1件の「やれること」につき、お金にならない価値のタグは **1〜2個まで**。全部乗せを防ぐ (下記3.4のルールと連動)。
- 可能な欄は自動指標を併記する (GSC指名検索数、フォロワー数、記事/repo数など)。自動指標が無い欄は「未測」と書いてよいが、「権威が上がる」のような根拠なしの断定は書けない — やれることの確かさの3段 (実測/一部実測/仮) と同じ基準をここにも適用する。
- 記入フォーマットは SROI のロジックモデルを流用し、**Output (すぐ見える結果) → Outcome (誰かの行動が変わる) → Impact (事業への波及)** の3段で書く。貨幣換算はしない (比率に潰さない)。

### 3.3 お金と合算しないための見せ方

- 「お金にならない価値は別の軸で見せて、合算しない」判定 (docs/design.md) をそのまま維持する。具体的には、台帳の一覧・`today` の出力で「お金の期待値」列と「お金にならない価値」列を**隣に並べて両方見せる**(1つの総合スコアに潰さない)。
- 「お金にならない価値」側は5欄のうちどれに何個タグが付いているかをレーダー状/棒状に可視化すると、合算せずに比較しやすい (将来アプリにする際のUI案)。

### 3.4 「お金にならない価値を理由に何でも正当化する」のを防ぐルール

1. **根拠なしの断定を禁止** — 先行指標の実測値が無い場合は「未測」と明記する。やれることの確かさの3段と同じ基準を適用し、根拠のない「実測」は「仮」に落とす (`add_item` の検証 (docs/design.md の「台帳の項目」) と一致)。
2. **タグ数の上限** — 1件あたり1〜2個までとし、5欄全部にチェックが付く案件は「お金にならない価値が無限に出てくる」状態として逆に疑う。
3. **期限付きの検証** — 「選択肢・将来の機会」「権威・評判・信頼」のようにすぐ数字にならない欄は、目標の管理に合わせて3〜6か月後に先行指標 (問い合わせ数・指名検索数等) が実際に動いたかを確認する。動かなければタグを外すか評価を下げる (SROIのImpact検証、Thinking in Betsの予想と結果の突き合わせに相当)。
4. **判断ログとの接続** — MCPの `log_decision` / `record_outcome` (判断と予想の記録、docs/design.md) と同じ仕組みで、「このお金にならない価値のおかげで何が起きたか」を記録し、後から予想と結果を突き合わせる。結果の良し悪しでなく、記録した先行指標が動いたかどうかで評価する。
5. **ボトルネック外では下げる** — ボトルネックの外を下げる判定 (TOC/制約理論、docs/design.md) と組み合わせ、お金にならない価値がどれだけ高くても、今期のボトルネック領域と無関係なら `today` の優先度は上げない。「お金にならないが効く」と「お金にならず今は効かない」を区別する。

---

## 4. 出典一覧

- Robert S. Kaplan & David P. Norton, "The Balanced Scorecard — Measures that Drive Performance", *Harvard Business Review*, 1992; "Putting the Balanced Scorecard to Work", *HBR*, 1993; *The Balanced Scorecard: Translating Strategy into Action*, Harvard Business School Press, 1996
- Leif Edvinsson & Michael S. Malone, *Intellectual Capital: Realizing Your Company's True Value by Finding Its Hidden Brainpower*, HarperBusiness, 1997
- Cal Newport, *So Good They Can't Ignore You: Why Skills Trump Passion in the Quest for Work You Love*, 2012
- David A. Aaker, *Managing Brand Equity*, Free Press, 1991
- Kevin Lane Keller, "Conceptualizing, Measuring, and Managing Customer-Based Brand Equity," *Journal of Marketing*, 1993
- Mark Granovetter, "The Strength of Weak Ties," *American Journal of Sociology*, Vol.78 No.6, 1973
- Robert D. Putnam, *Bowling Alone: The Collapse and Revival of American Community*, 2000
- Pierre Bourdieu, "The Forms of Capital," in *Handbook of Theory and Research for the Sociology of Education*, 1986
- Nassim Nicholas Taleb, *Antifragile: Things That Gain from Disorder*, Random House, 2012
- Jason Roberts, "Increasing Your Luck Surface Area", codusoperandi.com, 2010
- Roberts Enterprise Development Fund (REDF) / Cabinet Office (UK), SROI手法 (2000年初出・2009年改訂、Wikipedia記事経由で確認)
- W.K. Kellogg Foundation, *Logic Model Development Guide*, Battle Creek, Michigan, 2004
- Charles Handy, *The Age of Unreason*, Business Books, 1989 (ポートフォリオ・キャリアの初出とされる。本文該当章は未確認)

未確認のまま残した点: バランス・スコアカードの leading/lagging 用語の初出箇所、Edvinssonの「人的資本+構造的資本」厳密定式箇所、Newportの書籍出版社詳細、Kellerの2001年ピラミッド論文詳細、Taleb *Antifragile* の optionality 該当ページ、Personal Balance Sheet の特定の提唱者・原典。これらは数字・引用として本文や記事に使う際は再確認が必要。
