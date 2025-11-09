"""
Flaskアプリケーション本体
"""
import sys
from pathlib import Path

from flask import Flask
from flask_cors import CORS

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from config import FlaskConfig


def create_app():
    """Flaskアプリケーションを作成"""
    app = Flask(__name__)

    # 設定を読み込み
    app.config.from_object(FlaskConfig)

    # CORSを有効化
    CORS(app)

    # ルートをインポート
    from src.web.routes import register_routes
    register_routes(app)

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(
        host=FlaskConfig.HOST,
        port=FlaskConfig.PORT,
        debug=FlaskConfig.DEBUG
    )
