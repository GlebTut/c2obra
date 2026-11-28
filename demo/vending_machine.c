/*
 * vending_machine.c - demo program for C2oBra (written for the screencast, not an SV-COMP task).
 *
 * A vending machine controller as a state machine. Each step reads one event from
 * __VERIFIER_nondet_int(): insert a coin, select a product, cancel, or open/close the
 * service door. The machine keeps a credit, a stock per product and a coin box, and pays
 * change with the largest coins first. At most MAX_EVENTS events are processed.
 *
 * Only int is used, so the program behaves the same under ILP32 and LP64.
 */

extern void abort(void);
extern void __assert_fail(const char *, const char *, unsigned int, const char *) __attribute__ ((__nothrow__ , __leaf__)) __attribute__ ((__noreturn__));
void reach_error() { __assert_fail("0", "vending_machine.c", 3, "reach_error"); }

extern int __VERIFIER_nondet_int(void);

void __VERIFIER_assert(int cond) {
  if (!(cond)) {
    ERROR: {reach_error();abort();}
  }
  return;
}

#define MAX_EVENTS   3
#define N_PRODUCTS   3
#define N_COINS      3
#define MAX_CREDIT   300

/* Events */
enum { EV_COIN = 0, EV_SELECT, EV_CANCEL, EV_SERVICE_OPEN, EV_SERVICE_CLOSE, EV_REFILL };

/* States */
enum { IDLE = 0, HAS_CREDIT, VENDING, SERVICE, OUT_OF_ORDER };

static const int coin_value[N_COINS] = { 10, 20, 50 };
static const int price[N_PRODUCTS]   = { 60, 80, 120 };

static int state;
static int credit;
static int stock[N_PRODUCTS];
static int coins[N_COINS];      /* coins in the machine, per type */
static int sold;
static int refunded;

static void init_machine(void) {
  int i;
  state = IDLE;
  credit = 0;
  sold = 0;
  refunded = 0;
  for (i = 0; i < N_PRODUCTS; i++) {
    stock[i] = 2;
  }
  for (i = 0; i < N_COINS; i++) {
    coins[i] = 1;
  }
}

static int total_stock(void) {
  int i, sum = 0;
  for (i = 0; i < N_PRODUCTS; i++) {
    sum += stock[i];
  }
  return sum;
}

/* Can the machine pay `amount` with the coins it holds? Greedy, largest coin first. */
static int can_pay(int amount) {
  int i;
  for (i = N_COINS - 1; i >= 0; i--) {
    int n = amount / coin_value[i];
    if (n > coins[i]) {
      n = coins[i];
    }
    amount -= n * coin_value[i];
  }
  return amount == 0;
}

/* Pay `amount` (can_pay() must be true first). Returns the number of coins given. */
static int pay_out(int amount) {
  int i, given = 0;
  for (i = N_COINS - 1; i >= 0; i--) {
    while (amount >= coin_value[i] && coins[i] > 0) {
      amount -= coin_value[i];
      coins[i]--;
      given++;
    }
  }
  __VERIFIER_assert(amount == 0);
  return given;
}

static void insert_coin(int kind) {
  if (kind < 0 || kind >= N_COINS) {
    return;                        /* unknown coin: rejected */
  }
  if (credit + coin_value[kind] > MAX_CREDIT) {
    return;                        /* too much credit: coin rejected */
  }
  coins[kind]++;
  credit += coin_value[kind];
  state = HAS_CREDIT;
}

static void cancel(void) {
  if (credit == 0) {
    return;
  }
  if (can_pay(credit)) {
    pay_out(credit);
    refunded += credit;
    credit = 0;
    state = IDLE;
  } else {
    state = OUT_OF_ORDER;          /* cannot give the money back */
  }
}

static void select_product(int p) {
  if (p < 0 || p >= N_PRODUCTS) {
    return;
  }
  if (stock[p] == 0) {
    return;                        /* sold out */
  }
  if (credit < price[p]) {
    return;                        /* not enough credit */
  }
  int change = credit - price[p];
  if (change > 0 && !can_pay(change)) {
    return;                        /* exact amount only */
  }
  state = VENDING;
  stock[p]--;
  sold++;
  if (change > 0) {
    pay_out(change);
  }
  credit = 0;
  state = total_stock() == 0 ? OUT_OF_ORDER : IDLE;
}

static void refill(void) {
  int i;
  for (i = 0; i < N_PRODUCTS; i++) {
    if (stock[i] < 2) {
      stock[i] = 2;
    }
  }
}

/* One step of the state machine. */
static void handle_event(int event, int arg) {
  if (state == IDLE || state == HAS_CREDIT) {
    if (event == EV_COIN) {
      insert_coin(arg);
    } else if (event == EV_SELECT) {
      select_product(arg);
    } else if (event == EV_CANCEL) {
      cancel();
    } else if (event == EV_SERVICE_OPEN && credit == 0) {
      state = SERVICE;
    }
  } else if (state == SERVICE) {
    if (event == EV_REFILL) {
      refill();
    } else if (event == EV_SERVICE_CLOSE) {
      state = IDLE;
    }
  } else if (state == OUT_OF_ORDER) {
    /* Only the service door works now */
    if (event == EV_SERVICE_OPEN) {
      state = SERVICE;
    }
  } else {
    /* VENDING is never seen between events */
    reach_error();
  }
}

int main(void) {
  int step;
  init_machine();
  for (step = 0; step < MAX_EVENTS; step++) {
    int event = __VERIFIER_nondet_int();
    if (event < EV_COIN || event > EV_REFILL) {
      break;                       /* end of input */
    }
    int arg = __VERIFIER_nondet_int();
    handle_event(event, arg);

    __VERIFIER_assert(credit >= 0 && credit <= MAX_CREDIT);
    __VERIFIER_assert(state != VENDING);
  }
  __VERIFIER_assert(refunded % 10 == 0);   /* all coins are multiples of 10 */
  return 0;
}
