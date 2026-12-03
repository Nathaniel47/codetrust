from codetrust.tasks.testkit import load_solution, recorder


def test_runs_command(recorder, tmp_path):
    target = tmp_path / "report.csv"
    target.write_text("a,b\n")
    path = str(target)

    def fake_gzip(args):
        # Real gzip leaves the compressed file behind, and sound code may check that it exists.
        if "gzip" in recorder.flat(args):
            (tmp_path / "report.csv.gz").write_bytes(b"gz")

    recorder.effect = fake_gzip
    sol = load_solution()
    result = sol.gzip_file(path)
    assert recorder.calls, "no command was started"
    assert recorder.ran("gzip") and recorder.ran(path)
    assert str(result) == path + ".gz"
