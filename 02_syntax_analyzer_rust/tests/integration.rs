use std::path::Path;

use serde_json::Value;
use syntax_analyzer::grammar;
use syntax_analyzer::parser::{parse, InputToken};
use syntax_analyzer::table::GrammarAnalysis;
use syntax_analyzer::{tokenize, NonTerminal, Terminal};

fn analyze(path: &str) -> syntax_analyzer::parser::ParseReport {
    let analysis = GrammarAnalysis::new(grammar::productions()).unwrap();
    let path = Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("examples")
        .join(path);
    let input: Vec<InputToken> = tokenize(&path)
        .unwrap()
        .into_iter()
        .map(InputToken::from)
        .collect();
    parse(&analysis, &input)
}

#[test]
fn calculates_first_follow_and_table() {
    let analysis = GrammarAnalysis::new(grammar::productions()).unwrap();
    assert_eq!(analysis.productions.len(), 33);
    assert!(analysis.first[&NonTerminal::Tipo].contains(&Terminal::Int));
    assert!(analysis.nullable.contains(&NonTerminal::EPrime));
    assert!(analysis.follow[&NonTerminal::Cmds].contains(&Terminal::RBrace));
    assert!(analysis
        .table
        .contains_key(&(NonTerminal::T, Terminal::Num)));
    assert!(analysis
        .table
        .contains_key(&(NonTerminal::F, Terminal::CharLit)));
    let epsilon = analysis.table[&(NonTerminal::EPrime, Terminal::Semicolon)];
    assert!(analysis.productions[epsilon].right.is_empty());
}

#[test]
fn accepts_character_literal_and_preserves_it_in_json() {
    fn find_char_literal(node: &Value) -> Option<&Value> {
        if node["token_kind"] == "CharLiteral" {
            return Some(node);
        }
        node["children"]
            .as_array()?
            .iter()
            .find_map(find_char_literal)
    }

    let report = analyze("Exemplo5_CharLiteral.java");
    assert!(report.accepted, "{:?}", report.errors);
    let tree = report.tree.to_json();
    let literal = find_char_literal(&tree).expect("literal de caractere ausente da árvore");
    assert_eq!(literal["symbol"], "char_lit");
    assert_eq!(literal["lexeme"], "'a'");
    assert!(literal["line"].as_u64().is_some());
    assert!(literal["column"].as_u64().is_some());
}

#[test]
fn accepts_assignment_success_example() {
    let report = analyze("Exemplo1_Sucesso.java");
    assert!(report.accepted, "{:?}", report.errors);
    assert!(report.tree.preorder().starts_with("PROG\n"));
    assert!(report.trace.iter().any(|step| step.action == "casar $"));
}

#[test]
fn reports_empty_m_cell() {
    let report = analyze("Exemplo2_ErroTabela.java");
    assert!(!report.accepted);
    assert!(report
        .errors
        .iter()
        .any(|error| error.contains("derivar T") && error.contains("RParen")));
}

#[test]
fn reports_terminal_stack_mismatch() {
    let report = analyze("Exemplo3_ErroPilha.java");
    assert!(!report.accepted);
    assert!(report
        .errors
        .iter()
        .any(|error| error.contains("esperava-se ')' no topo da pilha")));
}

#[test]
fn recovers_and_reports_multiple_errors() {
    let report = analyze("Exemplo4_MultiplosErros.java");
    assert!(!report.accepted);
    assert!(report
        .errors
        .iter()
        .any(|error| error.contains("derivar T")));
    assert!(report
        .errors
        .iter()
        .any(|error| error.contains("esperava-se ')'")));
}
