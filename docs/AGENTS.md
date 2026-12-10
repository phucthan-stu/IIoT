# Technical Documentation Guidelines

## 1. General Requirements

- Write all documentation in professional technical Vietnamese.
- Follow the Microsoft Writing Style Guide and Google Developer Documentation Style Guide where applicable.
- Ensure technical accuracy, clarity, consistency, and maintainability.
- Avoid conversational language, subjective statements, and redundant content.
- Use present tense and active voice where appropriate.
- Define abbreviations and acronyms on their first occurrence.

## 2. Markdown Formatting

- Use a single H1 heading per document.
- Maintain a consistent heading hierarchy.
- Use numbered lists for sequential procedures.
- Use bullet lists for non-sequential information.
- Use Markdown tables for structured technical information.
- Use inline code for file paths, commands, variables, and function names.
- Use fenced code blocks with explicit language identifiers.
- Avoid emojis and decorative formatting.
- Use relative links for repository documentation.

## 3. Document Organization

Organize documentation into relevant sections:

- Overview
- Purpose and Scope
- System Architecture
- Technical Specifications
- Implementation Details
- Data Flow
- System Workflow
- Configuration
- Installation and Usage
- Error Handling
- Testing and Validation
- Troubleshooting
- Known Limitations
- References

Include only sections applicable to the document's purpose.

## 4. Technical Diagrams

Use Mermaid for technical diagrams:

| Diagram Type | Application |
|---|---|
| Flowchart | Processing logic and workflows |
| Sequence diagram | Communication between components |
| State diagram | State machines and device states |
| Class diagram | Software structure |
| Architecture diagram | System components and dependencies |
| ER diagram | Data models and database relationships |

All diagrams must accurately reflect the implementation and use valid Mermaid syntax.

## 5. Technical Accuracy

- Investigate the existing implementation before documenting it.
- Reference actual source files, functions, configuration parameters, and interfaces.
- Do not invent implementation details.
- Distinguish implemented functionality from proposed functionality.
- Explicitly document assumptions and limitations.
- Never expose credentials, private keys, access tokens, or other secrets.

## 6. Validation

Before completing a documentation task:

- Verify technical descriptions against the source code.
- Validate Markdown syntax and heading hierarchy.
- Validate Mermaid diagram syntax where tooling is available.
- Check internal links and file references.
- Remove duplicated and unnecessary content.
- Ensure commands and examples are consistent with the target environment.

## 7. Scope of Changes

- Modify documentation files only unless explicitly requested otherwise.
- Preserve existing technical information that remains valid.
- Do not modify application behavior.
- Report created files, updated files, validation results, and unresolved issues.