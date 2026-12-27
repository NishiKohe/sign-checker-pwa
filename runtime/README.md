# Sign Checker 並行運転
WindowsはPython 3.12を導入し、展開したリポジトリのruntimeでPowerShellから .\setup.ps1 を実行。ログオン時に起動し、初回は直ちに収集する。%LOCALAPPDATA%\SignChecker\state\status.txt で最終結果を確認。停止と登録解除は .\remove.ps1 で行い、DBは保持する。更新時は解除後に新しい版で再登録。
## Xの受信（初期状態は無効）

専用X開発アプリと利用可能なAPIクレジットが必要。費用上限を先に設定する。Windowsのユーザー環境変数 SIGN_X_TOKEN に専用Bearer Tokenを設定。共有PCでは他プロセスからの読み取りに注意。GitHubやチャットには貼らない。新しいPowerShellで次を実行する。

```powershell
cd "$env:LOCALAPPDATA\SignChecker\worker"
& ..\venv\Scripts\python.exe xstream.py
```

表示された3条件に同意した場合のみ、次で不足分をXに追加。既存の別ルールがある場合は中止する。

```powershell
& ..\venv\Scripts\python.exe xstream.py --register
```

Rules verified を確認してからユーザー環境変数 SIGN_X_ENABLED を 1 に設定して再ログオン。停止は0にしてタスクを停止し再ログオン。登録したルールはX側に残る。state内のx-status.txtに接続時刻またはエラーを記録。401/402/403は設定と残高を確認後再起動。切断中の投稿の自動回収は未対応。

SQLite outboxに投稿リンク・判定・外部リンクを保存。投稿本文は保存しない。通常の新着は1時間以内の他経路の同一URLを照合する。追加枠や先着は取りこぼし防止を優先し重複する場合がある。通知は未配信。
