/*
 * expr_parser.c - demo program for C2oBra (written for the screencast, not an SV-COMP task).
 *
 * A small recursive-descent parser and evaluator for integer expressions such as
 * "(1+2)*3-4/2". The input is LEN characters from __VERIFIER_nondet_char(), so Sikraken
 * chooses the text. Grammar:
 *
 *   expr   := term   { ('+' | '-') term }
 *   term   := factor { ('*' | '/' | '%') factor }
 *   factor := NUMBER | '-' factor | '(' expr ')'
 *
 * Only int and char are used, so the program behaves the same under ILP32 and LP64.
 */

extern void abort(void);
extern void __assert_fail(const char *, const char *, unsigned int, const char *) __attribute__ ((__nothrow__ , __leaf__)) __attribute__ ((__noreturn__));
void reach_error() { __assert_fail("0", "expr_parser.c", 3, "reach_error"); }

extern char __VERIFIER_nondet_char(void);

void __VERIFIER_assert(int cond) {
  if (!(cond)) {
    ERROR: {reach_error();abort();}
  }
  return;
}

#define LEN       8
#define MAX_DEPTH 4
#define LIMIT     100000

/* Error codes */
enum { OK = 0, ERR_CHAR, ERR_EXPECTED_NUMBER, ERR_PAREN, ERR_DIV_ZERO,
       ERR_OVERFLOW, ERR_DEPTH, ERR_TRAILING };

/* Token kinds */
enum { T_END = 0, T_NUM, T_PLUS, T_MINUS, T_STAR, T_SLASH, T_PERCENT,
       T_LPAREN, T_RPAREN, T_BAD };

static char text[LEN + 1];
static int  pos;          /* index of the next character in text */
static int  tok;          /* current token kind */
static int  tok_value;    /* value when tok == T_NUM */
static int  error;        /* first error seen, OK if none */
static int  depth;        /* current parenthesis depth */
static int  numbers_seen; /* statistics, checked at the end */
static int  ops_seen;

static int is_digit(char c) {
  return c >= '0' && c <= '9';
}

static int is_space(char c) {
  return c == ' ' || c == '\t';
}

static void set_error(int code) {
  /* Keep only the first error, it is the most useful one */
  if (error == OK) {
    error = code;
  }
}

/* Read the next token from text[pos..] into tok / tok_value. */
static void next_token(void) {
  while (pos < LEN && is_space(text[pos])) {
    pos++;
  }
  if (pos >= LEN || text[pos] == '\0') {
    tok = T_END;
    return;
  }
  char c = text[pos];
  if (is_digit(c)) {
    int value = 0;
    while (pos < LEN && is_digit(text[pos])) {
      value = value * 10 + (text[pos] - '0');
      if (value > LIMIT) {
        set_error(ERR_OVERFLOW);
        value = LIMIT;
      }
      pos++;
    }
    tok = T_NUM;
    tok_value = value;
    numbers_seen++;
    return;
  }
  pos++;
  switch (c) {
    case '+': tok = T_PLUS;    break;
    case '-': tok = T_MINUS;   break;
    case '*': tok = T_STAR;    break;
    case '/': tok = T_SLASH;   break;
    case '%': tok = T_PERCENT; break;
    case '(': tok = T_LPAREN;  break;
    case ')': tok = T_RPAREN;  break;
    default:
      tok = T_BAD;
      set_error(ERR_CHAR);
      break;
  }
}

/* Clamp a result so that later operations cannot overflow an int. */
static int clamp(int v) {
  if (v > LIMIT) {
    set_error(ERR_OVERFLOW);
    return LIMIT;
  }
  if (v < -LIMIT) {
    set_error(ERR_OVERFLOW);
    return -LIMIT;
  }
  return v;
}

static int parse_expr(void);

static int parse_factor(void) {
  if (error != OK) {
    return 0;
  }
  if (tok == T_NUM) {
    int v = tok_value;
    next_token();
    return v;
  }
  if (tok == T_MINUS) {
    next_token();
    return -parse_factor();
  }
  if (tok == T_LPAREN) {
    if (depth >= MAX_DEPTH) {
      set_error(ERR_DEPTH);
      return 0;
    }
    depth++;
    next_token();
    int v = parse_expr();
    depth--;
    if (tok != T_RPAREN) {
      set_error(ERR_PAREN);
      return v;
    }
    next_token();
    return v;
  }
  set_error(ERR_EXPECTED_NUMBER);
  return 0;
}

static int parse_term(void) {
  int left = parse_factor();
  while (error == OK && (tok == T_STAR || tok == T_SLASH || tok == T_PERCENT)) {
    int op = tok;
    ops_seen++;
    next_token();
    int right = parse_factor();
    if (op == T_STAR) {
      int a = left < 0 ? -left : left;
      int b = right < 0 ? -right : right;
      if (b != 0 && a > LIMIT / b) {   /* check before multiplying: no int overflow */
        set_error(ERR_OVERFLOW);
        left = 0;
      } else {
        left = left * right;
      }
    } else if (right == 0) {
      set_error(ERR_DIV_ZERO);
      left = 0;
    } else if (op == T_SLASH) {
      left = left / right;
    } else {
      left = left % right;
    }
  }
  return left;
}

static int parse_expr(void) {
  int left = parse_term();
  while (error == OK && (tok == T_PLUS || tok == T_MINUS)) {
    int op = tok;
    ops_seen++;
    next_token();
    int right = parse_term();
    left = clamp(op == T_PLUS ? left + right : left - right);
  }
  return left;
}

/* Parse the whole text; returns the value, error tells whether it is valid. */
static int evaluate(void) {
  pos = 0;
  error = OK;
  depth = 0;
  numbers_seen = 0;
  ops_seen = 0;
  next_token();
  if (tok == T_END) {
    set_error(ERR_EXPECTED_NUMBER);
    return 0;
  }
  int v = parse_expr();
  if (error == OK && tok != T_END) {
    set_error(tok == T_RPAREN ? ERR_PAREN : ERR_TRAILING);
  }
  return v;
}

static const char *error_name(int code) {
  switch (code) {
    case OK:                  return "ok";
    case ERR_CHAR:            return "bad character";
    case ERR_EXPECTED_NUMBER: return "number expected";
    case ERR_PAREN:           return "unbalanced parenthesis";
    case ERR_DIV_ZERO:        return "division by zero";
    case ERR_OVERFLOW:        return "overflow";
    case ERR_DEPTH:           return "nesting too deep";
    default:                  return "trailing input";
  }
}

int main(void) {
  int i;
  for (i = 0; i < LEN; i++) {
    text[i] = __VERIFIER_nondet_char();
  }
  text[LEN] = '\0';

  int value = evaluate();
  const char *msg = error_name(error);

  if (error == OK) {
    /* A valid expression has one more number than binary operators
       (unary minus is not counted as an operator). */
    __VERIFIER_assert(numbers_seen == ops_seen + 1);
    __VERIFIER_assert(value >= -LIMIT && value <= LIMIT);
  } else {
    __VERIFIER_assert(msg[0] != '\0');
  }
  return 0;
}
