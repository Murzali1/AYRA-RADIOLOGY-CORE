"""
Application Configuration

Controls behavior of graph engine, API, and frontend integration.
"""

from pathlib import Path

# ===== Graph Engine Configuration =====
class GraphEngineConfig:
    """Settings for the new graph-based reasoning engine (Alpha)."""

    ENABLED = True
    ALPHA_MODE = True  # Run both classic and graph engine in parallel

    # Mathematical stability
    SPECTRAL_RADIUS_TARGET = 0.94  # ρ(M) < 1 for guaranteed convergence
    CONVERGENCE_TICKS_MAX = 500
    CONVERGENCE_DELTA_THRESHOLD = 1e-7

    # Graph structure paths
    GRAPH_JSON_PATH = str(Path(__file__).parent / "core/graph_activation/minimal_graph.json")
    NODE_QUESTIONS_PATH = str(Path(__file__).parent / "core/graph_activation/node_questions.json")

    # Behavior
    CLAMP_ACTIVATIONS = True  # Keep all activations in [0, 1]
    NORMALIZE_ON_LOAD = True  # Ensure convergence at startup


# ===== API Configuration =====
class APIConfig:
    """Settings for FastAPI server."""

    HOST = "0.0.0.0"
    PORT = 8000
    DEBUG = False
    RELOAD = True

    # CORS
    CORS_ORIGINS = [
        "http://localhost:3000",
        "http://localhost:5173",  # Vite dev server
        "http://localhost:8081",  # Vite dev server (alt port)
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:8081",
    ]
    CORS_CREDENTIALS = True
    CORS_METHODS = ["*"]
    CORS_HEADERS = ["*"]


# ===== Frontend Configuration =====
class FrontendConfig:
    """Settings for the React/Vite frontend."""

    DEV_SERVER = "http://localhost:5173"
    BUILD_DIR = "frontend-v2/dist"
    ENABLE_DEV_MODE = True


# ===== Feature Flags =====
class Features:
    """Feature toggles for experimental features."""

    # Graph Engine
    GRAPH_ENGINE_ENABLED = True
    GRAPH_ALPHA_MODE = True

    # Cognitive Flight Recorder
    FLIGHT_RECORDER_ENABLED = True
    RECORD_BOTH_KERNELS = True  # Record reasoning from both classic and graph engines

    # Reasoning Transparency
    EXPLAIN_ENABLED = True
    DEBUG_GRAPHS_ENABLED = True  # Return full graph state in debug endpoints


# ===== Logging Configuration =====
class LoggingConfig:
    """Logging settings."""

    LEVEL = "INFO"
    FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    FILE_PATH = "logs/ayra.log"
    ENABLE_FILE_LOGGING = True


# ===== Runtime Configuration =====
def get_config(env: str = "dev") -> dict:
    """Get configuration for the given environment."""

    config = {
        "graph_engine": GraphEngineConfig.__dict__,
        "api": APIConfig.__dict__,
        "frontend": FrontendConfig.__dict__,
        "features": Features.__dict__,
        "logging": LoggingConfig.__dict__,
    }

    if env == "production":
        config["api"]["DEBUG"] = False
        config["api"]["RELOAD"] = False
        config["features"]["GRAPH_ALPHA_MODE"] = False  # Use only classic in prod initially

    return config


# Export config objects
config = get_config()
