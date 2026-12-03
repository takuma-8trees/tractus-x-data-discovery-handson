# 部品の識別子からデータを発見する：Tractus-Xハンズオン

詳細な構築・操作手順についてはNTT DATA TECHの該当記事をご覧ください。以下には記事への移管確認まで、既存の実行手順・検証上の注意事項も残しています。

## 参考元

- [Eclipse Tractus-X Umbrella（固定コミット）](https://github.com/eclipse-tractusx/tractus-x-umbrella/tree/4a742d58e53e6d0b9218c8a08fb3e2b85a5719a0)
- [バージョン設定](deploy/versions.json)、[イメージ固定設定](deploy/image-pins.json)、[出典とライセンス](NOTICE.md)

## 既存ソフトウェアの利用範囲

公式Umbrellaと各サービス、API例、Helm設定、PartAsPlannedサンプル構造を利用します。一部公式JavaアプリケーションはJARとライセンス文書を保持し、ARM64のJREに載せ替えています。公式ARM64配布物ではありません。

## 本リポジトリでの変更・追加内容

- `deploy/umbrella-lint-fix.patch`：上流テンプレートの局所修正。
- `deploy/`、`run/`：ローカル構成、ARM64向け再パッケージ、初期データ投入、探索・取得・検証を行うハンズオン資材。上流由来のAPI例や設定・サンプルの改変を含みます。

本番向け構成や認証済みデータスペースではありません。

## ライセンス

上流由来のコードはApache-2.0、ドキュメントはCC-BY-4.0など、それぞれの元のライセンスを維持します。詳細は [NOTICE.md](NOTICE.md) と [LICENSE-upstream-APACHE-2.0.txt](LICENSE-upstream-APACHE-2.0.txt) を参照してください。独立して作成した構築・起動、ARM64向けパッケージング、探索・検証スクリプトおよび設定の独自実装部分は [MIT License](LICENSE-MIT.txt) で提供します。公式Umbrellaのパッチ（`deploy/umbrella-lint-fix.patch`）の上流由来コードはApache-2.0を維持し、公式API例・設定・サンプルデータ等の転用・改変部分にもそれぞれの元のライセンスを適用します。MITは上流由来部分のライセンスを変更するものではありません。

**2026-11-28：Windows ARM64 / WSL2 Ubuntuで、初回準備から探索・取得までの通し実行を確認済み。** Docker内の公式ベースイメージのレイヤーと導入済みツールは再利用しています。`article/`と検証記録の`evidence/`はリポジトリに含めません。実行時には`evidence/`を自動作成し、今回の実行結果を保存します。

## 体験すること

製造業のデータスペースで、`P-001`という部品識別子と知りたい情報のsemanticIdを起点に、提供企業、コネクタ、DTR、サブモデルを探してJSONを取得します。利用側スクリプトは提供企業のBPN、提供側URL、Shell ID、Dataset IDを事前に読み込みません。認証先、Discovery Finder、自社EDCの入口は初期設定として持ちます。

1. Finderに`manufacturerPartId`を渡し、BPN DiscoveryのURLを得る。
2. BPN Discoveryに種類と`P-001`を渡し、提供企業のBPNを得る。
3. Finderに`bpn`を渡してEDC Discoveryを見つけ、Portal APIから企業のコネクタURLを得る。
4. 自社EDCで相手DIDとDSP通信パラメータを解決する。EDCはBDRSのBPN→DID対応を使う。
5. カタログの`dct:type`でDTRを選び、契約交渉・転送開始後にEDRを得る。
6. Provider Data Planeを経由してDTRを検索し、Shell Descriptorから目的のsemanticIdを選ぶ。
7. DescriptorにあるDataset IDとDSP URLでサブモデルの利用契約を別に結び、実データを取得する。

探索スクリプトが各サービスの応答から次の問い合わせを組み立てます。EDR、BPN、DID、semanticIdはサービスではなく、受け渡す情報です。

## 実測環境

デプロイ（サービスを配置して起動する作業）は、CPUアーキテクチャに応じて手順を選びます。起動後の探索・取得・検証手順は共通です。再現手順の基準はWindows ARM64上のWSL2 Ubuntuで、1台のマシン内のkindクラスタに配置します。ほかのARM64環境での再現は未確認です。

| 項目 | 検証した環境 |
|---|---|
| ホスト | Windows ARM64、WSL2 Ubuntu-24.04 |
| Docker | WSL内のEngine 28.4.0、Linux ARM64 |
| WSL割当 | 8 CPU、約7.5 GiBメモリ、2 GiB swap |
| Kubernetes | kind 0.33.0、Kubernetes 1.34.11、1ノード |
| ツール | Helm 3.19.0、kubectl 1.34.1、Python 3.12、PyYAML 6.0.1 |
| Umbrella | `4a742d58e53e6d0b9218c8a08fb3e2b85a5719a0` |
| DTR / Finder / BPN Discovery | 0.12.0 / 0.6.1 / 0.6.1 |
| EDC / IdentityHub / Issuer / BDRS | 0.12.3 / 0.3.2 / 0.3.2 / 0.6.0 |
| Portal / Ingress chart | 2.6.0 / ingress-nginx 4.14.5 |

初回の検証後、kindノードのDockerメモリ表示は約6.0 GiBでした。最小必要量の保証ではありません。イメージ取得用のディスク容量とインターネット接続も必要です。

**ARM64は通し動作確認済み、amd64は配置設定の検証のみで実機未検証です。** ARM64では一部イメージを載せ替え、amd64では固定した公式イメージを利用します。一部の公式イメージがamd64のみのため、公式JARとライセンス類を保持してARM64のJREに載せ替えています。公式配布ARM64イメージではありません。DTR・探索サービスはJava 17、IdentityHub・Issuerは元のJava 23、BDRSはJava 25です。digestは[固定イメージ設定](deploy/image-pins.json)とビルドスクリプトに固定しています。

## 配置と実験上の簡略化

版の選定は、公式Umbrellaの2026-11-20の固定コミットにある依存関係を土台とし、このハンズオンの探索・契約・取得を実測したものです。個別サービスの最新安定版を網羅比較した構成ではありません。2026-11-28に対象6リポジトリの公開タグを全ページ確認しましたが、DTR、Finder、BPN Discovery、IdentityHub、Issuer、BDRSの配布先にARM64タグは見つかりませんでした。調査時のログは公開資材に含めていません。

全サービスは専用kindクラスタ`tractus-discovery`に置きます。ホストの公開口は`127.0.0.1:18090`。WSLのクライアントはHTTPのHostヘッダーを指定してこの入口を使います。クラスタ内ではCoreDNSがアプリのホスト名をIngressへ解決します。ホストOSのhostsファイルは変更しません。

両社のEDC Control Plane・Data Plane・IdentityHub、Issuer、BDRS、Finder、BPN Discovery、DTR、simple-data-backend、Portal Administration API、Keycloak、DB、Vaultを実際に動かします。Portalの画面など不要なDeploymentは0レプリカです。探索サービスやEDCはモックではありません。

企業審査・オンボーディングは対象外で、`seed-services.py`が専用Portal DBに架空企業とコネクタを初期登録します。その後のBPN→コネクタ検索は本物のPortal APIを呼びます。部品・URLの登録は提供側の準備です。

HTTP、公開例のAPIキー、開発用Vault、認証を省いたDTR管理入口などを含むローカル実験構成です。ingress-nginxは[公式の保守終了告知](https://kubernetes.io/blog/2025/11/11/ingress-nginx-retirement/)に従い、この固定環境の再現用途に限定します。本番公開・運用の手順ではありません。各依存ソフトウェアの配布条件は[NOTICE](NOTICE.md)を確認してください。

## 初回準備

Ubuntu/WSLのbashで実行します。動作するDockerと`helm`、`kubectl`、`git`、`curl`、`python3`、PyYAMLが前提です。まずリポジトリを取得し、作業ディレクトリへ移動します。

```bash
git clone https://github.com/takuma-8trees/tractus-x-data-discovery-handson.git
cd tractus-x-data-discovery-handson
```

構築と実験の間はUbuntuターミナルを開いたままにしてください。今回の環境では短い`wsl --exec`呼び出しだけで操作すると、呼び出しの合間にWSLが終了・再起動し、kindコンテナの停止が観測されました。WSL内の`/tmp`も作業資材の保管場所には使いません。

### CPUを確認し、どちらか一方を選ぶ

```bash
uname -m
docker info --format '{{.Architecture}}'
```

Ubuntu側とDocker側の両方を確認します。`aarch64`または`arm64`ならARM64、`x86_64`または`amd64`ならamd64です。両者が異なる場合はここで止め、同じCPUのローカルDockerを使ってください。

### A ARM64のデプロイ手順

一部の公式JavaアプリケーションをARM64向けに載せ替えてから起動します。

```bash
LAB_ARCH=arm64 bash run/prepare.sh
LAB_ARCH=arm64 bash run/up.sh
```

### B amd64のデプロイ手順（実機未検証）

ARM64用の載せ替え・ビルド・読み込みを省き、amd64の公式イメージを使って起動します。

```bash
LAB_ARCH=amd64 bash run/prepare.sh
LAB_ARCH=amd64 bash run/up.sh
```

`LAB_ARCH`は、このコマンドで使う対象CPUを明示する指定です。スクリプトが手順を自動選択することはありません。選択と実環境が違う場合は処理を停止します。どちらの手順も、成功したら次の「手元で結果を確かめる」へ進みます。

`prepare.sh`は固定ソース取得、局所パッチ、依存Chart取得、ARM64手順の場合のみ載せ替えイメージのビルドを行います。kindはプロジェクト内`.tools/linux/`に配置します。`up.sh`はクラスタ、Ingress、DNS、サービス、資格情報、データを設定し、最後にテストを実行します。Kubeconfigは`.state/kubeconfig`に分離します。

ARM64イメージのビルドキャッシュを使わずに準備を確認する場合は、`LAB_ARCH=arm64 LAB_BUILD_NO_CACHE=1 bash run/prepare.sh`を実行します。公式のベースイメージのレイヤーはDocker内で再利用され得ます。固定digestは`deploy/image-pins.json`に含めています。過去の検証記録がなくても起動できます。

[Umbrellaパッチ](deploy/umbrella-lint-fix.patch)はYAML改行、IssuerのDBスキーマ待機、秘密値のシェルトレースを修正します。[後処理](run/post-render.py)はイメージ固定、ARM置換、リソース調整、DTR Ingressの不正なTLS分岐の回避などを行います。

失敗時は原因を確認してから`up.sh`を再実行します。`.state/`には資格情報があるので公開しません。`repair-initial-participants.py`は初期調査の復旧記録用で、通常の起動には使いません。

## 手元で結果を確かめる（CPU共通）

```bash
python3 run/discover.py --part-id P-001 \
  --semantic-id urn:samm:io.catenax.part_as_planned:2.0.0#PartAsPlanned
cat evidence/flow/data.json
python3 run/verify.py
```

期待する最終表示は`SUCCESS: P-001 -> BPNL000000000001 -> requested submodel data`。JSONの`partTypeInformation`には次の情報が入ります。

```json
{"manufacturerPartId":"P-001","classification":"product","nameAtManufacturer":"Cooling housing P-001"}
```

`evidence/flow/`に各段階の応答が残ります。URLとIDの受け渡し、DTRとサブモデルの別々の契約・転送IDを確認できます。アクセストークンは保存しません。データはPartAsPlannedの公式例を基にした架空データです。SAMMモデルに対する独立したスキーマ検証は未実施です。

認証なしのFinder呼び出しも確認できます。期待値はHTTP 401です。

```bash
curl -i -H 'Host: semantics.tx.test' -H 'Content-Type: application/json' \
  -d '{"types":["manufacturerPartId"]}' \
  http://127.0.0.1:18090/discoveryfinder/api/v1.0/administration/connectors/discovery/search
```

認証付きの正常系は`discover.py`が専用Keycloakからトークンを取得します。検証コマンドは、上記のclone先を開いたUbuntuターミナルで実行してください。

## 停止とデータ

BDRSと開発用Vaultはインメモリで、DBの永続ボリュームも無効です。WSL再起動後の追加確認ではVaultの秘密情報が失われ、DBに残った参加者の再有効化がHTTP 500になりました。この構成で中断・再開による状態保持は扱いません。WSLやkindを停止した場合は、専用クラスタとローカル資格情報を作り直して初期化してください。

クラスタとデータを削除する場合に限り、次を実行します。他のクラスタや既存コンテナには作用しません。

```bash
.tools/linux/kind delete cluster --name tractus-discovery
```

作り直す場合は、上のクラスタ削除を行った後、古い資格情報を退避してから起動します。Ubuntuターミナルを開いたまま実行してください。

```bash
mv .state ".state-before-rebuild-$(date +%Y%m%d-%H%M%S)"
LAB_ARCH=arm64 bash run/up.sh
```

amd64の場合は、最後の行を`LAB_ARCH=amd64 bash run/up.sh`に置き換えます。

退避先の`.state-*`もGit管理対象外です。古いIssuer APIキーを使い回さず、資格情報と登録データを新しいクラスタ用に作成します。
