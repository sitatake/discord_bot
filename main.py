import discord
from discord.ext import commands
import asyncio
import os
import requests
import json
import tempfile
import ctypes.util
import subprocess
import sys
from discord import opus


# Intents are required for the bot to work properly
intents = discord.Intents.default()
intents.message_content = True

# Global variable to keep track of the timer task (module level is fine if we reset it,
# but better to attach to bot or keep in closure if possible.
# For simplicity, we'll keep it here but reset it in create_bot or handle in command)
timer_task = None


def load_opus_lib():
    if opus.is_loaded():
        print("Opus is already loaded.")
        return

    lib_name = ctypes.util.find_library("opus")

    if not lib_name:
        # Try to find using brew --prefix
        try:
            result = subprocess.run(
                ["brew", "--prefix", "opus"], capture_output=True, text=True
            )
            if result.returncode == 0:
                prefix = result.stdout.strip()
                possible_path = os.path.join(prefix, "lib", "libopus.dylib")
                if os.path.exists(possible_path):
                    lib_name = possible_path
                    print(f"Found Opus via brew: {lib_name}")
        except Exception as e:
            print(f"Error checking brew: {e}")

    # Fallback to common paths if brew failed or not found
    if not lib_name:
        possible_paths = [
            "/opt/homebrew/lib/libopus.dylib",
            "/usr/local/lib/libopus.dylib",
        ]
        for path in possible_paths:
            if os.path.exists(path):
                lib_name = path
                break

    if lib_name:
        try:
            opus.load_opus(lib_name)
            if opus.is_loaded():
                print(f"SUCCESS: Opus loaded from {lib_name}")
        except Exception as e:
            print(f"CRITICAL ERROR: Failed to load Opus from {lib_name}: {e}")
    else:
        print(
            "CRITICAL ERROR: Could not find Opus library. Please ensure 'brew install opus' is run."
        )


# Load Opus immediately
load_opus_lib()


def get_ffmpeg_path():
    """
    FFmpegの実行ファイルパスを取得する。
    PyInstallerビルド内の同梱FFmpegを優先的に使用し、
    見つからない場合はシステムFFmpegを使用。
    """
    # PyInstallerビルドの場合、同梱されたFFmpegを探す
    if getattr(sys, 'frozen', False):
        # PyInstallerの一時実行ディレクトリ
        base_path = sys._MEIPASS
        bundled_ffmpeg = os.path.join(base_path, 'ffmpeg')

        if os.path.exists(bundled_ffmpeg) and os.access(bundled_ffmpeg, os.X_OK):
            print(f"[FFmpeg検出] 同梱FFmpegを使用: {bundled_ffmpeg}")
            return bundled_ffmpeg
        else:
            print(f"[FFmpeg警告] 同梱FFmpegが見つかりません: {bundled_ffmpeg}")

    # 開発環境またはフォールバック: システムFFmpegを探す
    system_paths = [
        '/opt/homebrew/bin/ffmpeg',  # Apple Silicon Mac (Homebrew)
        '/usr/local/bin/ffmpeg',      # Intel Mac (Homebrew)
        'ffmpeg',                      # PATH内を検索
    ]

    for ffmpeg_path in system_paths:
        try:
            # フルパスの場合は存在確認
            if os.path.isabs(ffmpeg_path):
                if os.path.exists(ffmpeg_path) and os.access(ffmpeg_path, os.X_OK):
                    print(f"[FFmpeg検出] システムFFmpegを使用: {ffmpeg_path}")
                    return ffmpeg_path
            else:
                # PATH内を検索
                result = subprocess.run(
                    ['which', ffmpeg_path],
                    capture_output=True,
                    text=True,
                    timeout=2
                )
                if result.returncode == 0:
                    found_path = result.stdout.strip()
                    print(f"[FFmpeg検出] PATHからFFmpegを発見: {found_path}")
                    return found_path
        except Exception as e:
            print(f"[FFmpeg検索エラー] {ffmpeg_path}: {e}")
            continue

    # FFmpegが見つからない
    print("[FFmpeg致命的エラー] FFmpegが見つかりません。音声再生はできません。")
    print("解決策: brew install ffmpeg を実行してFFmpegをインストールしてください。")
    return None


def get_pregenerated_voice_path(message_key, speaker="zundamon"):
    """
    事前生成された音声ファイルのパスを取得する。
    PyInstallerビルド内の同梱音声ファイルとローカルファイルの両方に対応。

    Args:
        message_key: メッセージキー ("work_start", "break_start", "stop")
        speaker: スピーカー名 (デフォルト: "zundamon")

    Returns:
        音声ファイルのパス（存在する場合）、存在しない場合はNone
    """
    # ファイル名マッピング
    filename_map = {
        "work_start": "work_start.wav",
        "break_start": "break_start.wav",
        "stop": "stop.wav"
    }

    if message_key not in filename_map:
        print(f"[音声ファイル] 未知のメッセージキー: {message_key}")
        return None

    filename = filename_map[message_key]

    # PyInstallerビルドの場合、同梱された音声ファイルを探す
    if getattr(sys, 'frozen', False):
        # PyInstallerの一時実行ディレクトリ
        base_path = sys._MEIPASS
        voice_file = os.path.join(base_path, "assets", "voices", speaker, filename)

        if os.path.exists(voice_file):
            print(f"[音声ファイル] 同梱ファイルを使用: {voice_file}")
            return voice_file
        else:
            print(f"[音声ファイル] 同梱ファイルが見つかりません: {voice_file}")
            return None
    else:
        # 開発環境: プロジェクトディレクトリ内のassetsフォルダ
        script_dir = os.path.dirname(os.path.abspath(__file__))
        voice_file = os.path.join(script_dir, "assets", "voices", speaker, filename)

        if os.path.exists(voice_file):
            print(f"[音声ファイル] 事前生成ファイルを使用: {voice_file}")
            return voice_file
        else:
            print(f"[音声ファイル] 事前生成ファイルが見つかりません: {voice_file}")
            return None


async def get_voice_file(message_key, speaker="zundamon", text=None):
    """
    音声ファイルを取得する（事前生成ファイル優先、なければ動的生成）

    Args:
        message_key: メッセージキー ("work_start", "break_start", "stop")
        speaker: スピーカー名（デフォルト: "zundamon"）
        text: 動的生成時のテキスト（事前生成ファイルがない場合に使用）

    Returns:
        音声ファイルのパス、または None
    """
    # Step 1: 事前生成ファイルを探す
    pregenerated_path = get_pregenerated_voice_path(message_key, speaker)
    if pregenerated_path:
        return pregenerated_path

    # Step 2: 事前生成ファイルがない場合、動的生成にフォールバック
    print(f"[音声ファイル] 事前生成ファイルがないため動的生成します")

    if not text:
        print(f"[音声ファイルエラー] 動的生成用のテキストが指定されていません")
        return None

    # スピーカー名をIDに変換（現在はずんだもん=1のみ対応）
    speaker_id_map = {
        "zundamon": 1,
        "default": 1
    }

    try:
        speaker_id = int(speaker)  # 数値の場合はそのまま使用
    except ValueError:
        speaker_id = speaker_id_map.get(speaker.lower(), 1)

    print(f"[音声ファイル] 動的生成: speaker={speaker_id}, text='{text}'")
    return await generate_voice(text, speaker=speaker_id)


async def generate_voice(text, speaker=1):
    print(f"[音声生成] テキスト: '{text}', スピーカー: {speaker}")
    host = "127.0.0.1"
    port = 50021
    params = (
        ("text", text),
        ("speaker", speaker),
    )
    try:
        print(f"[音声生成] VOICEVOXに接続中... (http://{host}:{port})")
        response1 = requests.post(f"http://{host}:{port}/audio_query", params=params)
        response1.raise_for_status()
        print("[音声生成] 音声クエリ取得完了")

        headers = {"Content-Type": "application/json"}
        response2 = requests.post(
            f"http://{host}:{port}/synthesis",
            headers=headers,
            params=params,
            data=json.dumps(response1.json()),
        )
        response2.raise_for_status()
        print("[音声生成] 音声合成完了")

        # Save to a temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as f:
            f.write(response2.content)
            print(f"[音声生成] 音声ファイル保存完了: {f.name}")
            return f.name
    except Exception as e:
        print(f"[音声生成エラー] {e}")
        return None


async def pomodoro_timer(ctx, speaker="zundamon"):
    print(f"[ポモドーロタイマー] タイマーループを開始します (スピーカー: {speaker})")
    cycle_count = 0
    while True:
        cycle_count += 1
        print(f"\n[ポモドーロタイマー] ===== サイクル {cycle_count} 開始 =====")

        # Work period
        print("[ポモドーロタイマー] 作業時間開始 (25分)")
        if ctx.guild.voice_client and ctx.guild.voice_client.is_connected():
            print(
                "[ポモドーロタイマー] ボイスチャンネルに接続中 - 音声通知を再生します"
            )
            voice_file = await get_voice_file(
                "work_start",
                speaker=speaker,
                text="作業開始なのだ！25分間集中するのだ！"
            )
            if voice_file:
                try:
                    ffmpeg_path = get_ffmpeg_path()
                    if ffmpeg_path:
                        print(f"[ポモドーロタイマー] 音声ファイルを再生中... (FFmpeg: {ffmpeg_path})")
                        source = discord.FFmpegPCMAudio(voice_file, executable=ffmpeg_path)

                        def after_playback(error):
                            if error:
                                print(f"[音声再生エラー] {error}")
                            else:
                                print("[音声再生] 再生完了")

                            # 再生完了後にファイルを削除（動的生成ファイルのみ）
                            try:
                                # 事前生成ファイル（assetsディレクトリ内）は削除しない
                                if os.path.exists(voice_file) and 'assets' not in voice_file:
                                    os.remove(voice_file)
                                    print(f"[クリーンアップ] 一時ファイル削除: {voice_file}")
                                elif 'assets' in voice_file:
                                    print(f"[クリーンアップ] 事前生成ファイルは保持: {voice_file}")
                            except Exception as e:
                                print(f"[クリーンアップエラー] ファイル削除失敗: {e}")

                        ctx.guild.voice_client.play(source, after=after_playback)
                        print("[ポモドーロタイマー] 音声再生開始")
                    else:
                        print("[ポモドーロタイマー] FFmpegが見つからないため音声再生をスキップします")
                except Exception as e:
                    print(f"[ポモドーロタイマー] 音声再生エラー: {type(e).__name__}: {e}")
                    import traceback
                    traceback.print_exc()
            else:
                print("[ポモドーロタイマー] 音声生成に失敗しました")
        else:
            print("[ポモドーロタイマー] ボイスチャンネルに未接続")

        await ctx.send("🍅 **作業開始なのだ！** 25分間集中するのだ！")
        print("🍅 **作業開始なのだ！** 25分間集中するのだ！")
        print("[ポモドーロタイマー] 25分間待機します...")
        await asyncio.sleep(25 * 60)  # 25 minutes

        # Break period
        print("\n[ポモドーロタイマー] 休憩時間開始 (5分)")
        if ctx.guild.voice_client and ctx.guild.voice_client.is_connected():
            print(
                "[ポモドーロタイマー] ボイスチャンネルに接続中 - 音声通知を再生します"
            )
            voice_file = await get_voice_file(
                "break_start",
                speaker=speaker,
                text="休憩なのだ！5分間休むのだ！"
            )
            if voice_file:
                try:
                    ffmpeg_path = get_ffmpeg_path()
                    if ffmpeg_path:
                        print(f"[ポモドーロタイマー] 音声ファイルを再生中... (FFmpeg: {ffmpeg_path})")
                        source = discord.FFmpegPCMAudio(voice_file, executable=ffmpeg_path)

                        def after_playback(error):
                            if error:
                                print(f"[音声再生エラー] {error}")
                            else:
                                print("[音声再生] 再生完了")

                            # 再生完了後にファイルを削除（動的生成ファイルのみ）
                            try:
                                # 事前生成ファイル（assetsディレクトリ内）は削除しない
                                if os.path.exists(voice_file) and 'assets' not in voice_file:
                                    os.remove(voice_file)
                                    print(f"[クリーンアップ] 一時ファイル削除: {voice_file}")
                                elif 'assets' in voice_file:
                                    print(f"[クリーンアップ] 事前生成ファイルは保持: {voice_file}")
                            except Exception as e:
                                print(f"[クリーンアップエラー] ファイル削除失敗: {e}")

                        ctx.guild.voice_client.play(source, after=after_playback)
                        print("[ポモドーロタイマー] 音声再生開始")
                    else:
                        print("[ポモドーロタイマー] FFmpegが見つからないため音声再生をスキップします")
                except Exception as e:
                    print(f"[ポモドーロタイマー] 音声再生エラー: {type(e).__name__}: {e}")
                    import traceback
                    traceback.print_exc()
            else:
                print("[ポモドーロタイマー] 音声生成に失敗しました")
        else:
            print("[ポモドーロタイマー] ボイスチャンネルに未接続")

        await ctx.send("☕ **休憩なのだ！** 5分間休むのだ！")
        print("☕ **休憩なのだ！** 5分間休むのだ！")
        print("[ポモドーロタイマー] 5分間待機します...")
        await asyncio.sleep(5 * 60)  # 5 minutes
        print(f"[ポモドーロタイマー] サイクル {cycle_count} 完了")


def create_bot():
    bot = commands.Bot(command_prefix="!", intents=intents)

    @bot.event
    async def on_ready():
        print("=" * 50)
        print(f"[Bot起動] ログイン成功: {bot.user.name} (ID: {bot.user.id})")
        print(f"[Bot起動] 接続サーバー数: {len(bot.guilds)}")
        for guild in bot.guilds:
            print(f"  - {guild.name} (ID: {guild.id})")
        print("[Bot起動] コマンドプレフィックス: !")
        print("[Bot起動] 利用可能コマンド: !pomo start, !pomo stop")
        print("=" * 50)
        bot.timer_task = None

    @bot.command(name="pomo")
    async def pomo(ctx, action: str, speaker: str = "zundamon"):
        print(
            f"\n[コマンド受信] !pomo {action} {speaker} (ユーザー: {ctx.author.name}, サーバー: {ctx.guild.name})"
        )

        if action.lower() == "start":
            print("[コマンド処理] タイマー開始処理を実行中...")

            # Connect to voice if user is in one
            if ctx.author.voice:
                channel = ctx.author.voice.channel
                print(
                    f"[ボイス接続] ユーザーがボイスチャンネルに参加中: {channel.name}"
                )

                try:
                    if ctx.voice_client is None:
                        print(
                            f"[ボイス接続] ボイスチャンネルに接続開始... ({channel.name})"
                        )
                        print(
                            f"[ボイス接続デバッグ] チャンネルID: {channel.id}, サーバーID: {channel.guild.id}"
                        )
                        import sys

                        print(
                            f"[ボイス接続デバッグ] 実行環境: frozen={getattr(sys, 'frozen', False)}"
                        )
                        await channel.connect()
                        print("[ボイス接続] 接続完了 ✓")
                    elif ctx.voice_client.channel != channel:
                        print(
                            f"[ボイス接続] 別のチャンネルに移動中... ({ctx.voice_client.channel.name} -> {channel.name})"
                        )
                        await ctx.voice_client.move_to(channel)
                        print("[ボイス接続] 移動完了 ✓")
                    else:
                        print(f"[ボイス接続] 既に接続済み: {channel.name}")
                except Exception as e:
                    print(f"[ボイス接続エラー] 例外発生: {type(e).__name__}: {e}")
                    import traceback

                    print("[ボイス接続エラー] トレースバック:")
                    traceback.print_exc()
                    await ctx.send(f"⚠️ ボイスチャンネルへの接続に失敗したのだ: {e}")
            else:
                print("[ボイス接続] ユーザーがボイスチャンネルに参加していません")
                await ctx.send(
                    "⚠️ ボイスチャンネルに参加してからコマンドを実行すると、音声通知が有効になるのだ。"
                )

            if ctx.bot.timer_task is None or ctx.bot.timer_task.done():
                print(f"[タイマー] 新しいポモドーロタイマーを開始します (スピーカー: {speaker})")
                ctx.bot.timer_task = bot.loop.create_task(pomodoro_timer(ctx, speaker=speaker))
                await ctx.send(f"ポモドーロタイマーを開始したのだ！(スピーカー: {speaker})")
                print("[タイマー] タイマータスク開始完了")
            else:
                print("[タイマー] タイマーは既に実行中です")
                await ctx.send("タイマーは既に実行中なのだ！")

        elif action.lower() == "stop":
            print("[コマンド処理] タイマー停止処理を実行中...")

            if ctx.bot.timer_task and not ctx.bot.timer_task.done():
                print("[タイマー] タイマーを停止します")

                if ctx.guild.voice_client and ctx.guild.voice_client.is_connected():
                    print("[ボイス通知] 停止メッセージを音声で通知します")
                    voice_file = await get_voice_file(
                        "stop",
                        speaker=speaker,
                        text="ポモドーロタイマーを停止したのだ。"
                    )
                    if voice_file:
                        try:
                            ffmpeg_path = get_ffmpeg_path()
                            if ffmpeg_path:
                                print(f"[ボイス通知] 音声ファイルを再生中... (FFmpeg: {ffmpeg_path})")
                                source = discord.FFmpegPCMAudio(voice_file, executable=ffmpeg_path)

                                def after_playback(error):
                                    if error:
                                        print(f"[音声再生エラー] {error}")
                                    else:
                                        print("[音声再生] 再生完了")

                                    # 再生完了後にファイルを削除（動的生成ファイルのみ）
                                    try:
                                        # 事前生成ファイル（assetsディレクトリ内）は削除しない
                                        if os.path.exists(voice_file) and 'assets' not in voice_file:
                                            os.remove(voice_file)
                                            print(f"[クリーンアップ] 一時ファイル削除: {voice_file}")
                                        elif 'assets' in voice_file:
                                            print(f"[クリーンアップ] 事前生成ファイルは保持: {voice_file}")
                                    except Exception as e:
                                        print(f"[クリーンアップエラー] ファイル削除失敗: {e}")

                                ctx.guild.voice_client.play(source, after=after_playback)
                                print("[ボイス通知] 音声再生開始")
                            else:
                                print("[ボイス通知] FFmpegが見つからないため音声再生をスキップします")
                        except Exception as e:
                            print(f"[ボイス通知] 音声再生エラー: {type(e).__name__}: {e}")
                            import traceback
                            traceback.print_exc()
                    else:
                        print("[ボイス通知] 音声生成に失敗しました")

                ctx.bot.timer_task.cancel()
                ctx.bot.timer_task = None
                print("[タイマー] タイマータスクをキャンセルしました")
                await ctx.send("🛑 ポモドーロタイマーを停止したのだ。ずんだもんなのだ")
            else:
                print("[タイマー] 実行中のタイマーがありません")
                await ctx.send("現在実行中のタイマーはないのだ。")

            # Disconnect from voice
            if ctx.voice_client:
                print(
                    f"[ボイス切断] ボイスチャンネルから切断中... ({ctx.voice_client.channel.name})"
                )
                await ctx.voice_client.disconnect()
                print("[ボイス切断] 切断完了")
            else:
                print("[ボイス切断] ボイスチャンネルに接続していません")

        else:
            print(f"[コマンドエラー] 不明なアクション: {action}")
            await ctx.send("使い方: `!pomo start` または `!pomo stop` なのだ")

    return bot


if __name__ == "__main__":
    from dotenv import load_dotenv

    load_dotenv()

    token = os.getenv("DISCORD_TOKEN")
    if token:
        bot = create_bot()
        bot.run(token)
    else:
        print("Error: DISCORD_TOKEN environment variable not set.")
        print(
            "Please set it or paste your token in the code (not recommended for sharing)."
        )
