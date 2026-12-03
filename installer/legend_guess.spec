from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

ROOT = Path(SPECPATH).parent
WEB = ROOT / "frontend" / ".output" / "public"
if not (WEB / "index.html").exists():
    raise SystemExit("Build the page first: cd frontend && npm ci && npx nuxi generate")

hidden = (collect_submodules("uvicorn") + collect_submodules("langchain_openai") + collect_submodules("langgraph")
          + collect_submodules("twenty") + ["tiktoken_ext.openai_public", "tiktoken_ext"])
datas = [(str(ROOT / "schema.sql"), "."), (str(ROOT / "schema_postgres.sql"), "."), (str(WEB), "web")]
datas += collect_data_files("certifi") + collect_data_files("tiktoken")

analysis = Analysis(
    [str(ROOT / "installer" / "run_game.py")],
    pathex=[str(ROOT)],
    datas=datas,
    hiddenimports=hidden,
    excludes=["pytest", "psycopg", "psycopg_pool", "psycopg_binary", "langgraph.checkpoint.postgres", "IPython"],
)
pyz = PYZ(analysis.pure)
exe = EXE(
    pyz,
    analysis.scripts,
    [],
    exclude_binaries=True,
    name="LegendGuess",
    console=False,
    icon=str(ROOT / "installer" / "icon.ico"),
)
COLLECT(exe, analysis.binaries, analysis.datas, name="LegendGuess")
