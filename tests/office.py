"""Starts a clean LibreOffice, with its own profile and the extension installed, and drives it."""

import os
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

import uno
from com.sun.star.beans import PropertyValue

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import build  # noqa: E402

QUIET = """<?xml version="1.0" encoding="UTF-8"?>
<oor:items xmlns:oor="http://openoffice.org/2001/registry" xmlns:xs="http://www.w3.org/2001/XMLSchema">
<item oor:path="/org.openoffice.Office.Common/Misc"><prop oor:name="FirstRun" oor:op="fuse"><value>false</value></prop></item>
<item oor:path="/org.openoffice.Office.Common/Misc"><prop oor:name="ShowTipOfTheDay" oor:op="fuse"><value>false</value></prop></item>
<item oor:path="/org.openoffice.Office.Common/Misc"><prop oor:name="ShowDonation" oor:op="fuse"><value>false</value></prop></item>
<item oor:path="/org.openoffice.Setup/Product"><prop oor:name="ooSetupLastVersion" oor:op="fuse"><value>99.9</value></prop></item>
<item oor:path="/org.openoffice.Setup/Product"><prop oor:name="LastTimeGetInvolvedShown" oor:op="fuse"><value>4102444800</value></prop></item>
<item oor:path="/org.openoffice.Setup/Product"><prop oor:name="LastTimeDonateShown" oor:op="fuse"><value>4102444800</value></prop></item>
</oor:items>
"""


def find_soffice():
    path = os.environ.get("SOFFICE") or shutil.which("soffice")
    if not path:
        raise SystemExit("LibreOffice is not installed. Set SOFFICE to the path of the soffice program.")
    return Path(os.path.realpath(path))


class Office:
    def __init__(self, display=None):
        self.soffice = find_soffice()
        self.home = Path(tempfile.mkdtemp(prefix="office-test-"))
        self.profile = f"-env:UserInstallation={(self.home / 'profile').as_uri()}"
        (self.home / "profile" / "user").mkdir(parents=True)
        (self.home / "profile" / "user" / "registrymodifications.xcu").write_text(QUIET, "utf-8")
        self.env = {**os.environ, "SAL_USE_VCLPLUGIN": "gen" if display else "svp"}
        if display:
            self.env["DISPLAY"] = display
        self.process = None
        result = subprocess.run(
            [self.soffice.with_name("unopkg.com" if os.name == "nt" else "unopkg"), "add", self.profile, "--suppress-license", str(build.build())],
            capture_output=True, text=True, timeout=180, env=self.env,
        )
        if result.returncode:
            raise RuntimeError("The extension did not install:\n" + result.stdout + result.stderr)
        self.start(display)

    def start(self, display):
        pipe = "office" + uuid.uuid4().hex
        self.log = (self.home / "log.txt").open("w+", encoding="utf-8")
        options = [] if display else ["--headless"]
        self.process = subprocess.Popen(
            [self.soffice, self.profile, *options, "--norestore", "--nologo", "--nodefault", f"--accept=pipe,name={pipe};urp;"],
            stdout=self.log, stderr=self.log, env=self.env,
        )
        local = uno.getComponentContext()
        resolver = local.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", local)
        end = time.time() + 120
        while True:
            try:
                self.ctx = resolver.resolve(f"uno:pipe,name={pipe};urp;StarOffice.ComponentContext")
                break
            except Exception:
                if time.time() > end or self.process.poll() is not None:
                    raise RuntimeError("LibreOffice did not start:\n" + self.output()) from None
                time.sleep(0.2)
        self.desktop = self.create("com.sun.star.frame.Desktop")

    def create(self, service):
        return self.ctx.ServiceManager.createInstanceWithContext(service, self.ctx)

    def output(self):
        self.log.flush()
        return (self.home / "log.txt").read_text("utf-8", "replace")

    def open(self, url="private:factory/scalc", **properties):
        values = tuple(PropertyValue(k, 0, v, 0) for k, v in properties.items())
        return self.desktop.loadComponentFromURL(url, "_blank", 0, values)

    def command(self, doc, url):
        """The same as choosing it in the menu."""
        doc.CurrentController.Frame.activate()
        self.create("com.sun.star.frame.DispatchHelper").executeDispatch(doc.CurrentController.Frame, url, "", 0, ())

    def shut(self, doc):
        """Close a document. LibreOffice 26.8 for Windows sometimes falls when one is closed right after a
        change, with or without this extension (11 times in 1413 without it); no person is that fast."""
        if sys.platform == "win32":
            time.sleep(0.4)
        doc.close(True)

    def close(self):
        try:
            self.desktop.terminate()
        except Exception:
            pass  # The connection breaks while it says goodbye.
        try:
            self.process.wait(30)
        except subprocess.TimeoutExpired:
            self.process.kill()
        self.log.close()
        shutil.rmtree(self.home, ignore_errors=True)
