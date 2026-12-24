# セキュリティの方針

## 直す版

脆弱性を直すのは最新版だけ。報告の前に、最新版 (`bestnext --version` で見る。最新は [CHANGELOG.md](CHANGELOG.md) のいちばん上の版) でも起きるかを確かめてください。

## 報告のしかた

脆弱性は**公開の issue に書かないでください**。

GitHub の private vulnerability reporting で、非公開で報告してください。
この repo の [Security タブ](https://github.com/kenimo49/bestnext/security) を開き、**Report a vulnerability** を押します。
報告は repo の管理者 (運営: 合同会社 Propel-Lab) だけが読めます。

書いてあると助かるもの:

- bestnext の版 (`bestnext --version`)
- OS と Python の版 (`python3 --version`)
- 入れ方 (`uv tool install`・`pip install`・入れずに clone した場所から動かしている)
- 再現の手順と、攻める側がそれで何をできるか

非公開の報告でも、本物の台帳・日報・お金の数字・人や会社の名前は貼らないでください。再現は見本の台帳 (`examples/ledger`) か架空の1件で書いてください。

## 返事

7日以内に返事をするようにしています。7日たっても返事が無ければ、報告にコメントを足してください。
