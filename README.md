# schema.org aligned CMS Frontend (Python)

[![Tests](https://github.com/ericbinek/cms-frontend-python-ssr/actions/workflows/test.yml/badge.svg)](https://github.com/ericbinek/cms-frontend-python-ssr/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
![Version](https://img.shields.io/badge/version-0.4.0-blue.svg)
![Status](https://img.shields.io/badge/status-work_in_progress-orange.svg)
![Build in public](https://img.shields.io/badge/build-in_public-ff69b4.svg)
![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)
![Python 3.14](https://img.shields.io/badge/Python-3.14-blue.svg)

A server rendered web frontend for a schema.org aligned CMS, written in plain Python 3.14.

There is no `requirements.txt` and no virtual environment to manage. It serves semantic HTML from `http.server`, with no template engine and no build step.

It renders read-only list and detail views for 14 schema.org entity types such as BlogPosting, Person, and Organization, reading from the CMS API over HTTP. Content is managed through the separate admin interface.

A conformance test suite defines the markup and behavior.

## Status: work in progress (v0.4.0)

This is an ongoing build-in-public project, shared only for community and communication purposes. Do not deploy it in production. Do not rely on its interfaces or data format remaining stable.

## No virtualenv

Modern Python usually pushes you into a virtual environment before you can `pip install` anything (PEP 668). Here there is nothing to install, so there is no venv to create. The whole thing is the standard library: `http.server`, `json`, `unittest`. Run it with the system `python3`.

## Requirements

- Python 3.14 or newer

## Installation

```sh
git clone https://github.com/ericbinek/cms-frontend-python-ssr.git
cd cms-frontend-python-ssr
cp .env.example .env
```

## Running

```sh
python3 -m app
```

The server listens on `PORT` (default 4004).

## Usage

Open http://localhost:4004/ in a browser. Each entity has a list view at `/<plural>`
and a detail view at `/<plural>/:id`. The frontend is read-only; content is managed through the admin interface.

Configure the upstream API via the `API_BASE_URL` environment variable.

## Entities

- `BlogPosting`
- `Person`
- `Organization`
- `WebPage`
- `ImageObject`
- `VideoObject`
- `AudioObject`
- `CategoryCode`
- `CategoryCodeSet`
- `DefinedTerm`
- `DefinedTermSet`
- `Comment`
- `WebSite`
- `SiteNavigationElement`

## Testing

```sh
python3 -m unittest discover tests
```

## Contributing

Contributions are welcome. This is a build-in-public project, so issues, questions, and ideas count as much as pull requests. If you send code, keep it on the standard library with no new dependencies, use type hints, and keep the conformance suite green, since the tests are the contract. Run them with `python3 -m unittest discover tests`.

See [CONTRIBUTING.md](CONTRIBUTING.md) for the full guidelines.

## License

MIT. See [LICENSE](LICENSE).
