#!/usr/bin/env python3
"""
VOICEVOX音声事前生成スクリプト

ポモドーロタイマーで使用する音声メッセージを事前生成します。
実行前にVOICEVOXを起動してください（http://127.0.0.1:50021）
"""

import requests
import os


def generate_voice_file(text, speaker_id, output_path):
    """
    VOICEVOXを使って音声ファイルを生成する

    Args:
        text: 読み上げるテキスト
        speaker_id: スピーカーID（1=ずんだもん）
        output_path: 出力ファイルパス
    """
    host = "127.0.0.1"
    port = 50021

    print(f"[音声生成] テキスト: '{text}', スピーカーID: {speaker_id}")

    # Step 1: 音声合成用のクエリを作成
    params = (("text", text), ("speaker", speaker_id))
    print(f"[Step 1] クエリ作成中... {host}:{port}/audio_query")

    try:
        response1 = requests.post(
            f"http://{host}:{port}/audio_query",
            params=params,
            timeout=10
        )
        response1.raise_for_status()
        print("[Step 1] クエリ作成成功")
    except requests.exceptions.RequestException as e:
        print(f"[エラー] クエリ作成失敗: {e}")
        print("VOICEVOXが起動していることを確認してください")
        return False

    # Step 2: 音声合成を実行
    params2 = (("speaker", speaker_id),)
    print(f"[Step 2] 音声合成中... {host}:{port}/synthesis")

    try:
        response2 = requests.post(
            f"http://{host}:{port}/synthesis",
            params=params2,
            data=response1.content,
            timeout=10
        )
        response2.raise_for_status()
        print("[Step 2] 音声合成成功")
    except requests.exceptions.RequestException as e:
        print(f"[エラー] 音声合成失敗: {e}")
        return False

    # Step 3: ファイルに保存
    try:
        # ディレクトリが存在することを確認
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        with open(output_path, "wb") as f:
            f.write(response2.content)
        print(f"[Step 3] ファイル保存完了: {output_path}")
        print(f"         ファイルサイズ: {len(response2.content)} bytes")
        return True
    except Exception as e:
        print(f"[エラー] ファイル保存失敗: {e}")
        return False


def main():
    """メイン処理：3つのメッセージを事前生成"""

    print("=" * 60)
    print("VOICEVOX音声事前生成スクリプト")
    print("=" * 60)
    print()
    print("【重要】実行前にVOICEVOXを起動してください")
    print("起動確認: http://127.0.0.1:50021/docs")
    print()

    # 生成するメッセージの定義
    messages = [
        {
            "text": "作業開始なのだ！25分間集中するのだ！",
            "filename": "work_start.wav",
            "description": "作業開始メッセージ"
        },
        {
            "text": "休憩なのだ！5分間休むのだ！",
            "filename": "break_start.wav",
            "description": "休憩開始メッセージ"
        },
        {
            "text": "ポモドーロタイマーを停止したのだ。",
            "filename": "stop.wav",
            "description": "タイマー停止メッセージ"
        }
    ]

    # ずんだもんのスピーカーID
    speaker_id = 1
    speaker_name = "ずんだもん"

    print(f"スピーカー: {speaker_name} (ID: {speaker_id})")
    print(f"生成ファイル数: {len(messages)}")
    print()

    # 各メッセージを生成
    success_count = 0
    failed_count = 0

    for i, message in enumerate(messages, 1):
        print(f"\n[{i}/{len(messages)}] {message['description']}")
        print("-" * 60)

        output_path = os.path.join("assets", "voices", "zundamon", message["filename"])

        if generate_voice_file(message["text"], speaker_id, output_path):
            success_count += 1
            print(f"✓ 成功")
        else:
            failed_count += 1
            print(f"✗ 失敗")

    # 結果サマリー
    print()
    print("=" * 60)
    print("生成完了")
    print("=" * 60)
    print(f"成功: {success_count}/{len(messages)}")
    print(f"失敗: {failed_count}/{len(messages)}")
    print()

    if failed_count > 0:
        print("⚠️  一部のファイル生成に失敗しました")
        print("   VOICEVOXが正しく起動しているか確認してください")
        return 1
    else:
        print("✓ すべてのファイル生成に成功しました")
        print()
        print("生成されたファイル:")
        for message in messages:
            path = os.path.join("assets", "voices", "zundamon", message["filename"])
            if os.path.exists(path):
                size = os.path.getsize(path)
                print(f"  - {path} ({size:,} bytes)")
        return 0


if __name__ == "__main__":
    exit(main())
