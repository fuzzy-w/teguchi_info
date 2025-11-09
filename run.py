"""
アプリケーション起動スクリプト
"""
import sys
from pathlib import Path

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.web.app import create_app
from config import FlaskConfig

if __name__ == "__main__":
    app = create_app()

    print("\n" + "="*60)
    print("機関投資家手口分析アプリケーション")
    print("="*60)
    print(f"\nアプリケーションを起動します...")
    print(f"URL: http://{FlaskConfig.HOST}:{FlaskConfig.PORT}")
    print(f"デバッグモード: {FlaskConfig.DEBUG}\n")
    print("終了するには Ctrl+C を押してください")
    print("="*60 + "\n")

    app.run(
        host=FlaskConfig.HOST,
        port=FlaskConfig.PORT,
        debug=FlaskConfig.DEBUG
    )
