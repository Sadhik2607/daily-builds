from . import terminal, json_reporter, sarif_reporter, html_reporter, csv_reporter

RENDERERS = {
    "terminal": terminal.render,
    "json": json_reporter.render,
    "sarif": sarif_reporter.render,
    "html": html_reporter.render,
    "csv": csv_reporter.render,
}
