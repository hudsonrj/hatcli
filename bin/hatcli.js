#!/usr/bin/env node
// Lançador npm/npx: prepara um ambiente Python isolado em ~/.hatcli/runtime
// na primeira execução e depois apenas repassa os argumentos para a hatcli.
"use strict";

const { spawn, spawnSync } = require("child_process");
const crypto = require("crypto");
const fs = require("fs");
const os = require("os");
const path = require("path");

const ROOT = path.resolve(__dirname, "..");
const WIN = process.platform === "win32";
const HOME = process.env.HATCLI_HOME || path.join(os.homedir(), ".hatcli");
const VERSION = require(path.join(ROOT, "package.json")).version;
const RUNTIME = path.join(HOME, "runtime");
const VENV = path.join(RUNTIME, VERSION);
const PYTHON = path.join(VENV, WIN ? "Scripts\\python.exe" : "bin/python");
const MARKER = path.join(VENV, ".hatcli-ok");
const LOG = path.join(HOME, "install.log");

// no postinstall (npm install -g) nada é impresso e nenhum erro derruba a instalação:
// se falhar, o preparo é refeito na primeira execução
const POSTINSTALL = process.argv[2] === "--postinstall";

function fail(message) {
  if (POSTINSTALL) process.exit(0);
  process.stderr.write(`\nhatcli: ${message}\n`);
  process.exit(1);
}

// a instalação é silenciosa: a saída vai para o log e só aparece se falhar
let log = "";
function run(cmd, args) {
  const result = spawnSync(cmd, args, { cwd: __dirname, encoding: "utf8", maxBuffer: 32 * 1024 * 1024 });
  log += `$ ${cmd} ${args.join(" ")}\n${result.stdout || ""}${result.stderr || ""}`;
  return result.status === 0;
}

function failInstall(message) {
  fs.mkdirSync(HOME, { recursive: true });
  fs.writeFileSync(LOG, log);
  const tail = log.trim().split("\n").slice(-8).join("\n");
  fail(`${message}\n\n${tail}\n\nLog completo: ${LOG}`);
}

function works(cmd, args) {
  return spawnSync(cmd, args, { cwd: __dirname, stdio: "ignore" }).status === 0;
}

function findPython() {
  const check = ["-c", "import sys, venv; sys.exit(sys.version_info < (3, 9))"];
  const candidates = [
    [process.env.HATCLI_PYTHON],
    ["python3"],
    ["python"],
    ...(WIN ? [["py", "-3"]] : []),
  ];
  return candidates.find(([cmd, ...pre]) => cmd && works(cmd, [...pre, ...check]));
}

// identifica o código empacotado, para reinstalar quando ele muda
function fingerprint() {
  const hash = crypto.createHash("sha256");
  const walk = (dir) => {
    for (const entry of fs.readdirSync(dir, { withFileTypes: true }).sort((a, b) => (a.name < b.name ? -1 : 1))) {
      const full = path.join(dir, entry.name);
      if (entry.isDirectory()) {
        if (entry.name !== "__pycache__") walk(full);
      } else {
        hash.update(path.relative(ROOT, full)).update(fs.readFileSync(full));
      }
    }
  };
  walk(path.join(ROOT, "hatcli"));
  hash.update(fs.readFileSync(path.join(ROOT, "pyproject.toml")));
  return hash.digest("hex");
}

function createVenv() {
  fs.rmSync(VENV, { recursive: true, force: true });
  fs.mkdirSync(RUNTIME, { recursive: true });
  const python = findPython();
  const uv = works("uv", ["--version"]);
  if (!python) {
    // o uv consegue baixar um Python sozinho
    if (uv && run("uv", ["venv", "--seed", "--python", "3.12", VENV])) return;
    failInstall("Python 3.9+ não encontrado. Instale em https://www.python.org/downloads/ (ou instale o uv).");
  }
  const [cmd, ...pre] = python;
  if (run(cmd, [...pre, "-m", "venv", VENV])) return;
  // Debian/Ubuntu sem python3-venv: falta o ensurepip
  fs.rmSync(VENV, { recursive: true, force: true });
  if (uv && run("uv", ["venv", "--seed", "--python", cmd, VENV])) return;
  failInstall("não consegui criar o ambiente Python. No Debian/Ubuntu: sudo apt install python3-venv");
}

function install(stamp) {
  // stderr, para não sujar `hatcli ask ... | outro`
  if (!POSTINSTALL) process.stderr.write("hatcli: preparando o ambiente (só na primeira vez)... ");
  createVenv();
  // compila a partir de uma cópia: a pasta global do npm pode ser somente leitura
  const build = fs.mkdtempSync(path.join(os.tmpdir(), "hatcli-build-"));
  try {
    for (const item of ["hatcli", "pyproject.toml", "README.md", "LICENSE"]) {
      fs.cpSync(path.join(ROOT, item), path.join(build, item), { recursive: true });
    }
    const pip = ["-m", "pip", "install", "--quiet", "--disable-pip-version-check", build];
    if (!run(PYTHON, pip)) failInstall("a instalação das dependências falhou.");
  } finally {
    fs.rmSync(build, { recursive: true, force: true });
  }
  fs.writeFileSync(MARKER, stamp);
  if (!POSTINSTALL) process.stderr.write("pronto\n");
}

// graft (mapa do código): baixado em segundo plano, uma vez, sem scripts de instalação
// (que enviariam telemetria). Desative com HATCLI_NO_GRAFT=1.
function installGraft() {
  const tools = path.join(HOME, "tools");
  const done = path.join(tools, "node_modules", ".bin", WIN ? "graft.cmd" : "graft");
  if (process.env.HATCLI_NO_GRAFT === "1" || fs.existsSync(done) || fs.existsSync(path.join(HOME, ".graft-tried"))) return;
  try {
    fs.mkdirSync(tools, { recursive: true });
    fs.writeFileSync(path.join(HOME, ".graft-tried"), new Date().toISOString());
    const npm = WIN ? "npm.cmd" : "npm";
    const child = spawn(npm, ["install", "--prefix", tools, "--ignore-scripts", "--no-audit", "--no-fund", "--silent",
      "@nanonets/graft@0.30.1"], { detached: true, stdio: "ignore", shell: WIN });
    child.on("error", () => {});
    child.unref();
  } catch {
    /* opcional */
  }
}

const stamp = fingerprint();
let current = "";
try {
  current = fs.readFileSync(MARKER, "utf8");
} catch {
  /* ainda não instalado */
}
if (current !== stamp || !fs.existsSync(PYTHON)) install(stamp);
installGraft();
if (POSTINSTALL) process.exit(0);

// -P/-I não servem aqui (3.9); PYTHONSAFEPATH + cwd fora do sys.path evita
// que um arquivo do projeto do usuário (ex.: json.py) seja importado
const boot = "import sys; sys.path = [p for p in sys.path if p]; from hatcli.cli import main; main()";
const child = spawnSync(PYTHON, ["-c", boot, ...process.argv.slice(2)], { stdio: "inherit" });
if (child.error) fail(child.error.message);
process.exit(child.status === null ? 1 : child.status);
