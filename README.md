# Discord ポモドーロ Bot

ポモドーロタイマー（25分の作業、5分の休憩）機能を持つDiscord Botです。GUIアプリケーションとして、またはコマンドラインから起動できます。

## 機能

- ✅ ポモドーロタイマー（25分作業 + 5分休憩）
- 🎙️ **ずんだもんボイス通知**（事前生成音声で高速再生）
- 🗣️ **スピーカー選択機能**（ずんだもんや他のVOICEVOXキャラクター）
- 🖥️ **GUIアプリケーション**（macOS .app バンドル）
- 💬 **Discordボイスチャンネル対応**
- 🚀 **完全自己完結型**（FFmpeg・PyNaCl同梱、VOICEVOXなしで動作）

---

## 🚀 クイックスタート（GUIアプリ）

### 必要なもの
1. **Discord Bot トークン**（下記のセットアップ手順を参照）
2. ~~**VOICEVOX エンジン**~~ **不要！**（事前生成音声が同梱されています）

### 起動方法

1. **アプリケーションを開く**
   ```
   dist/Discord_Pomodoro_Bot.app
   ```
   Finderでダブルクリックして起動します。

2. **初回起動時**
   - macOSが「開発元を確認できない」と警告する場合:
     - 右クリック → 「開く」を選択
     - 再度「開く」をクリック

3. **ボットを起動**
   - GUIウィンドウで「**Start Bot**」ボタンをクリック
   - ログに "Logged in as ..." と表示されれば成功

4. **Discord で使用**
   - ボイスチャンネルに入る
   - テキストチャンネルで `!pomo start` を実行
   - ずんだもんの音声で通知が流れます！

---

## 📋 初期セットアップ

### 1. Discord Bot トークンの取得

1. [Discord Developer Portal](https://discord.com/developers/applications) にアクセス
2. 「New Application」をクリックして新しいアプリケーションを作成
3. 左メニューの「Bot」タブに移動
4. 「Add Bot」をクリック
5. トークンをコピー（「Reset Token」→「Copy」）
6. **重要**: 「Privileged Gateway Intents」で以下を有効化:
   - ✅ Message Content Intent
   - ✅ Server Members Intent（オプション）

### 2. Botをサーバーに招待

1. Developer Portalの「OAuth2」→「URL Generator」を開く
2. **SCOPES**: `bot` にチェック
3. **BOT PERMISSIONS**: 以下にチェック
   - `Read Messages/View Channels`
   - `Send Messages`
   - `Read Message History`
   - `Connect`（ボイス機能用）
   - `Speak`（ボイス機能用）
4. 生成されたURLをブラウザで開き、サーバーを選択して招待

### 3. 環境変数の設定

`.env`ファイルを作成（プロジェクトのルートディレクトリ）:

```bash
DISCORD_TOKEN=あなたのDiscordBotトークン
```

**⚠️ 注意**: `.env`ファイルは `.gitignore` に含まれているため、Gitにコミットされません。

---

## 💻 開発者向け: コマンドラインから実行

### 依存関係のインストール

```bash
# uvを使用（推奨）
uv sync

# または手動でインストール
uv pip install -r requirements.txt
```

### 追加の依存関係（開発環境のみ）

**macOS:**
```bash
# FFmpeg（音声処理）
brew install ffmpeg

# Opus（Discord音声コーデック）
brew install opus

# Python Tkinter（GUI）
brew install python-tk@3.14
```

### 音声ファイルの事前生成（初回のみ）

```bash
# VOICEVOXを起動してから実行
uv run python generate_voices.py
```

### Botをコマンドラインから起動

```bash
# uvを使用（推奨）
uv run python main.py

# または仮想環境を有効化して実行
source .venv/bin/activate
python main.py
```

### GUIをコマンドラインから起動

```bash
uv run python gui.py
```

---

## 🎮 使い方

### Discord コマンド

#### タイマー開始（デフォルト：ずんだもん）
```
!pomo start
```
- ボイスチャンネルに入っている場合、ずんだもんの音声通知が流れます
- 25分の作業時間が開始されます

#### タイマー開始（スピーカー指定）
```
!pomo start zundamon
!pomo start 3
```
- `zundamon`: ずんだもん（デフォルト、事前生成音声で高速）
- `3`: VOICEVOX スピーカーID 3（動的生成、VOICEVOXが必要）

#### タイマー停止
```
!pomo stop
```
- 現在のタイマーを停止します
- 停止音声が流れます
- ボイスチャンネルから退出します

### GUIアプリケーション

- **Start Bot**: Discordボットを起動
- **Stop Bot**: Discordボットを停止
- **ログウィンドウ**: ボットの動作状況を表示

---

## 🔧 アプリケーションの再ビルド

### 事前準備：音声ファイルの生成

**初回ビルド前、またはスピーカーを追加する場合のみ必要：**

1. VOICEVOXを起動（`http://127.0.0.1:50021`）
2. 音声ファイルを生成：
   ```bash
   uv run python generate_voices.py
   ```
3. 生成確認：
   ```bash
   ls -lh assets/voices/zundamon/
   # 3つのWAVファイルが表示されればOK
   ```

### アプリのビルド

設定を変更した場合や、新しい音声を追加した場合：

```bash
# ビルドディレクトリをクリーンアップ
rm -rf build dist

# PyInstallerでビルド（specファイル使用）
uv run pyinstaller Discord_Pomodoro_Bot.spec --noconfirm
```

**ビルド確認ポイント：**
- `INFO: FFmpeg found at ...` が表示される
- `INFO: Voice files to bundle:` で3ファイルすべてに✓が表示される

**ビルド後の確認：**
```bash
# 音声ファイルが含まれているか確認
find dist/Discord_Pomodoro_Bot.app -name "*.wav"
# 3つのWAVファイルパスが表示されればOK
```

ビルドされたアプリは `dist/Discord_Pomodoro_Bot.app` に生成されます。

---

## 📦 プロジェクト構成

```
discord_bot/
├── main.py                          # ボット本体（コマンドライン版）
├── gui.py                           # GUIアプリケーション
├── generate_voices.py               # 音声ファイル事前生成スクリプト
├── Discord_Pomodoro_Bot.spec        # PyInstallerビルド設定
├── requirements.txt                 # Python依存関係
├── pyproject.toml                   # プロジェクト設定
├── uv.lock                          # uv依存関係ロックファイル
├── mise.toml                        # 開発環境設定
├── .env                             # 環境変数（Discordトークン）
├── .python-version                  # Pythonバージョン指定（3.14）
├── assets/                          # アセットファイル
│   └── voices/                      # 音声ファイル
│       └── zundamon/                # ずんだもん音声
│           ├── work_start.wav       # 作業開始音声
│           ├── break_start.wav      # 休憩開始音声
│           └── stop.wav             # 停止音声
├── build/                           # ビルド一時ファイル
└── dist/                            # ビルドされたアプリ
    └── Discord_Pomodoro_Bot.app     # macOSアプリケーションバンドル
        └── Contents/
            └── MacOS/
                ├── Discord_Pomodoro_Bot      # 実行ファイル
                ├── ffmpeg                    # 同梱FFmpeg
                └── assets/                   # 同梱音声ファイル
```

---

## 🛠️ トラブルシューティング

### GUIアプリが起動しない

ターミナルからエラーを確認:
```bash
./dist/Discord_Pomodoro_Bot.app/Contents/MacOS/Discord_Pomodoro_Bot
```

### Botが接続できない

- `.env`ファイルに正しいトークンが設定されているか確認
- Discord Developer Portalで「Message Content Intent」が有効か確認
- Botがサーバーに招待されているか確認

### 音声が再生されない

**✅ デフォルト（ずんだもん）の場合：**
- 事前生成音声が同梱されているため、VOICEVOXは不要です
- ビルド時に音声ファイルが含まれているか確認：
  ```bash
  find dist/Discord_Pomodoro_Bot.app -name "*.wav"
  ```
- 3ファイル表示されない場合は、`generate_voices.py`を実行して再ビルド

**⚠️ 他のスピーカーを使う場合：**
- VOICEVOXエンジンが起動しているか確認（`http://localhost:50021`）
- `!pomo start 3`のようにスピーカーIDを指定

### ボイスチャンネルに接続できない（PyNaClエラー）

**エラーメッセージ：**
```
RuntimeError: PyNaCl library needed in order to use voice
```

**解決策：**
- PyNaClは自動同梱されているため、このエラーは通常発生しません
- 発生した場合は再ビルドしてください：
  ```bash
  rm -rf build dist
  uv run pyinstaller Discord_Pomodoro_Bot.spec --noconfirm
  ```

### 音声ファイルが生成できない

**エラーメッセージ：**
```
[エラー] クエリ作成失敗: Connection refused
```

**解決策：**
1. VOICEVOXが起動しているか確認：
   ```bash
   curl http://127.0.0.1:50021/version
   ```
2. VOICEVOXを起動してから再実行：
   ```bash
   uv run python generate_voices.py
   ```

### FFmpegエラーが出る（開発環境）

**エラーメッセージ：**
```
[FFmpeg致命的エラー] FFmpegが見つかりません
```

**解決策（開発環境のみ）：**
```bash
brew install ffmpeg
```

**注意：** ビルド済みアプリにはFFmpegが同梱されているため、エンドユーザーは不要です。

### `tkinter`エラーが出る（開発環境）

```bash
brew install python-tk@3.14
```

---

## 🔒 セキュリティ

- **Discordトークンを共有しない**: `.env`ファイルは絶対にGitにコミットしないでください
- **`.gitignore`を確認**: `.env`が含まれていることを確認してください

---

## 📝 ライセンス

このプロジェクトは個人利用を目的としています。

---

## 🙏 クレジット

- **Discord.py**: Discord Bot開発フレームワーク
- **VOICEVOX**: 音声合成エンジン（ずんだもんボイス）
- **PyInstaller**: macOSアプリケーションバンドル作成
- **FFmpeg**: 音声デコード・エンコードライブラリ
- **PyNaCl**: Discord音声暗号化ライブラリ
- **uv**: 高速Python パッケージマネージャー

---

## 📚 技術スタック

- **Python**: 3.14
- **discord.py**: 2.6.4+
- **VOICEVOX**: 0.24.1（音声生成）
- **FFmpeg**: 8.0.1（音声処理、アプリに同梱）
- **PyNaCl**: 1.6.1+（音声暗号化、アプリに同梱）
- **PyInstaller**: 6.16.0（アプリビルド）
- **tkinter**: GUI フレームワーク
