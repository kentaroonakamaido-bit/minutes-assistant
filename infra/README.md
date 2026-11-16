# infra/（AWS の構成）

運営が用意した Terraform です。受講者は Section 15.4 で、代表の1人が動かすだけです（Terraform を書く練習は、Want の Chapter 13）。
`terraform apply` で、28 のリソースを作ります（15分ほど。RDS に時間がかかる）。

## 作るもの（東京リージョン ap-northeast-1）
| ファイル | 作るもの |
|---|---|
| network.tf | VPC（10.0.0.0/16）を1つ、AZ を2つ。パブリックサブネット 10.0.1.0/24・10.0.2.0/24（ALB と ECS）、プライベートサブネット 10.0.21.0/24・10.0.22.0/24（RDS）。NAT Gateway は使わない |
| security.tf | セキュリティグループ：インターネット → ALB（80）→ ECS のタスク（80）→ RDS（5432）の順にだけ通す |
| alb.tf | ALB（minutes-alb、HTTP の80番）と、ターゲットグループ（minutes-tg。ヘルスチェックは /api/v1/health） |
| ecr.tf | イメージの保管庫 minutes-web、minutes-api（タグはコミットの SHA） |
| ecs.tf | クラスター minutes、サービス api（Fargate Spot、ARM64、タスクの数 1）、タスク定義 minutes（コンテナ web と api） |
| rds.tf | RDS for PostgreSQL 18（db.t4g.micro、シングル AZ、DB 名 training_db。パスワードは random_password） |
| ssm.tf | 秘密の値の名前：/minutes/DATABASE_URL、/minutes/JWT_SECRET、/minutes/ANTHROPIC_API_KEY（値は代表が入れる） |
| iam.tf | タスクの実行ロール（ECR からイメージを取る、ログを書く、/minutes/ の秘密の値を読む） |
| logs.tf | ログ（CloudWatch Logs の /ecs/minutes。7日で消える） |
| outputs.tf | アプリの URL など（scripts/deploy.sh が読む） |
| github_oidc.tf | CD のための OIDC のロール（Want の Section 14.3、14.4。変数を入れたときだけ作る） |

## 動かし方（代表の1人）
順番と確かめ方は、`/deploy` のスキルのチェックリストに沿って進めます。

AWS のアカウントと IAM Identity Center（SSO）のユーザーは、運営がチームごとに用意します。代表は、運営からの招待を受けてから始めます（ルートユーザーは使いません）。

```sh
aws configure sso --profile minutes      # 最初の1回だけ（運営から届いた SSO の URL などを入れる）
aws sso login --profile minutes          # 作業する日ごとに
export AWS_PROFILE=minutes               # このターミナルで使うプロファイル
cd infra && terraform init && terraform apply && cd ..

# 秘密の値を SSM に入れる（値を画面やファイルに残さない）
aws ssm put-parameter --name /minutes/DATABASE_URL --type SecureString --value "$(terraform -chdir=infra output -raw database_url)"
aws ssm put-parameter --name /minutes/JWT_SECRET --type SecureString --value "$(openssl rand -hex 32)"
read -rs KEY && aws ssm put-parameter --name /minutes/ANTHROPIC_API_KEY --type SecureString --value "$KEY"

git status                              # 何も出ないこと（コミットしていない変更があると、deploy.sh は止まる）
./scripts/deploy.sh                     # イメージを送る → 本番の表を新しくする → ECS を入れ直す
./scripts/deploy.sh seed                # 初期データ（名簿の8名と会議シリーズ3件）を入れる
terraform -chdir=infra output alb_url   # アプリの URL
```

- `terraform apply` の直後は、まだイメージが無いので、ECS のタスクの起動の失敗が続きます。`./scripts/deploy.sh` を流すと直ります。
- `read -rs KEY` は、打った文字を画面に出さずに受け取ります。API キーは、チームで1本に決めたものを使います。
- デモでログインするときは、代表が画面を共有して入ります（SEED_PASSWORD をチャットに書きません）。

## 料金と止め方
- 動かしている間は、ALB、RDS、ECS のタスク、パブリック IPv4 などに料金がかかります。目安は1日あたり 1.9〜2.6 ドルほど（例。東京リージョン）です。正しい金額は、AWS の料金のページで確かめます。
- 消し忘れに気づけるように、先に AWS Budgets で予算のアラートを設定しておきます（例 月30ドル。Section 12.4）。
- 使い終わったら、必ず消します：`terraform -chdir=infra destroy`。SSM の3つの値は Terraform の外で入れたので、続けて消します：`aws ssm delete-parameters --names /minutes/DATABASE_URL /minutes/JWT_SECRET /minutes/ANTHROPIC_API_KEY`。最後に、AWS のコンソールの請求の画面で、料金が増えていないことを確かめます。

## 気をつけること
- `terraform.tfstate`（作ったものの記録）は、この PC にだけ置きます。DB のパスワードが入るので、コミットしません（.gitignore に入っています）。destroy が終わるまで消さないでください。消すと、Terraform から片付けられなくなります。
- `terraform apply` をやり直しても、`./scripts/deploy.sh` が登録したタスク定義の新しい版は戻りません（`ignore_changes = [task_definition]`）。
- 本番も HTTP で動かします（独自のドメインと HTTPS は使わない。ブートキャンプの制約）。実際のサービスでは HTTPS にして、Cookie に Secure を付けます。
