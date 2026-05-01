# Typst

A markup-based typesetting system designed for technical and scientific documents.

## Features

- **Lightweight Markup**: Simple, intuitive syntax similar to Markdown
- **Professional Output**: Generates high-quality PDFs
- **Mathematical Typesetting**: Built-in support for complex equations
- **Fast Compilation**: Rapid document rendering
- **Flexible Styling**: Powerful templating and styling system
- **Cross-platform**: Works on Windows, macOS, and Linux

## Installation

```bash
cargo install typst-cli
```

## Quick Start

Create a file `document.typ`:

```typst
= My Document

This is a paragraph with *bold* and _italic_ text.

$ x = frac(-b plus.minus sqrt(b^2 - 4a c), 2a) $
```

Compile it:

```bash
typst compile document.typ document.pdf
```

## Documentation

For comprehensive documentation, examples, and guides, visit the [official Typst documentation](https://typst.app/docs).

## Contributing

Contributions are welcome! Please feel free to submit pull requests or open issues for bugs and feature requests.

## License

Typst is released under the Apache License 2.0.
