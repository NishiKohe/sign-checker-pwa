# Sign Checker 並行運転
WindowsはPython 3.12を導入し、展開したリポジトリのruntimeでPowerShellから .\setup.ps1 を実行。ログオン時に起動し、初回は直ちに収集する。%LOCALAPPDATA%\SignChecker\state\status.txt で最終結果を確認。停止と登録解除は .\remove.ps1 で行い、DBは保持する。更新時は解除後に新しい版で再登録。以下はDocker利用時のみ。

リポジトリ直下で実行。既存のPagesとActionsは独立して動く。永続ボリュームは1プロセス専用でUID 10001が書き込めるようにする。

```sh
python runtime/test_worker.py
docker build -t sign-worker -f runtime/Dockerfile .
docker run -d --name sign-worker --restart unless-stopped -v sign-state:/state sign-worker
docker exec sign-worker python worker.py --health
docker logs --tail 30 sign-worker
docker stop sign-worker
```

初回成功は基準データのみ。以降は30分間隔を目標に全体を逐次収集し、失敗時は10分後に再試行。INTERVAL_SECONDSの下限は900秒。/state/radar.sqlite に最新フィード、案件、90日分の実行履歴、未配信の差分候補を保存。チェック結果 degraded は部分取得、failed は収集失敗。最終成功から90分超または直近失敗でヘルスチェック異常。Docker単体では異常通知は送られない。outbox は精査前の候補で外部配信はしない。Xストリーム、Web公開、メール送信は別系統。ボリュームを削除すると履歴が消える。
