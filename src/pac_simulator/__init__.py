def main() -> None:
    import uvicorn

    uvicorn.run("pac_simulator.main:app", host="127.0.0.1", port=8000, reload=False)
