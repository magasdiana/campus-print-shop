# Lab 3 — Behavior

## Sequence diagram: UC1 Place Print Order

```mermaid
sequenceDiagram
    actor Customer
    participant Web as Web App
    participant API
    participant DB as Database
    participant Pay as Payment Provider

    Note over Customer,Web: the files are added, the print settings are chosen and the price is shown (steps 1–2)
    Customer->>Web: confirm the order
    Web->>API: POST /print-orders
    API->>DB: read the paper formats and their stock
    DB-->>API: rows
    alt the file is empty or has an unsupported format (4a)
        API-->>Web: 400 Bad Request, with the reason
        Web-->>Customer: shows the reason
    else the paper format is out of stock (4b)
        API-->>Web: 409 Conflict, with the reason
        Web-->>Customer: shows the reason
    else the order is allowed
        API->>DB: insert the PrintOrder (Submitted) with its print items
        DB-->>API: saved
        API->>Pay: request the payment
        alt the payment is confirmed (step 7)
            Pay-->>API: confirmed
            API->>DB: set the status Paid and insert the Payment
            DB-->>API: saved
            API-->>Web: 201 Created, with the PrintOrder (Paid)
            Web-->>Customer: shows the order and its status
        else the payment is declined (7a)
            Pay-->>API: declined
            API-->>Web: 402 Payment Required, the PrintOrder stays Submitted
            Web-->>Customer: offers to pay again
        else Payment Provider does not answer (7b)
            Pay--xAPI: no reply within the time limit
            API-->>Web: 202 Accepted, the PrintOrder stays Submitted
            Web-->>Customer: asks to check the status later
        end
    end
```

How it follows the use case:

| Use case | In the diagram |
|---|---|
| steps 1–2: Customer adds files, price is shown | не намальовано: нота над першим повідомленням каже, що це відбувається на екрані до запиту |
| step 3: Customer confirms | `confirm the order`, `POST /print-orders` |
| step 4: System checks | читання з бази (формати паперу й залишки) і перевірка файлу в API |
| extension 4a: файл порожній або непідтримуваний | перша гілка зовнішнього `alt`: `400 Bad Request` |
| extension 4b: паперу немає в наявності | друга гілка зовнішнього `alt`: `409 Conflict` |
| step 5: System stores the PrintOrder (Submitted) | `insert the PrintOrder (Submitted) with its print items` |
| steps 6–7: payment | `request the payment`, `confirmed` від Payment Provider |
| step 8: Paid, queue, result | `set the status Paid and insert the Payment`, `201 Created`, `shows the order and its status` |
| extension 7a: оплату відхилено | друга гілка внутрішнього `alt`: `402 Payment Required` |
| extension 7b: Payment Provider не відповідає | третя гілка внутрішнього `alt`: `202 Accepted` |

## State machine: PrintOrder

```mermaid
stateDiagram-v2
    direction LR
    [*] --> Submitted : placeOrder
    Submitted --> Paid : paymentConfirmed / record the payment
    Submitted --> Cancelled : cancel
    Submitted --> Cancelled : after(15 min)
    Paid --> Printing : startPrinting [enough paper in stock] / assign the Operator
    Paid --> Cancelled : cancel / refund the payment
    Printing --> Ready : markReady
    Ready --> Collected : handOver
    Cancelled --> Cancelled : paymentConfirmed / refund the payment
    Collected --> [*]
    Cancelled --> [*]
```

The states are the values of the enumeration in the [class diagram](../2-structure/README.md).

## State-event table

Кожен стан зустрічається з кожною подією. У клітинці стоїть одне з чотирьох: **→ State** (перехід), **reject** (користувач отримує помилку, нічого не змінюється), **ignore** (нічого не змінюється й помилки немає) або **n/a** (така подія в цьому стані не трапляється). Порожніх клітинок немає.

| State \ Event | paymentConfirmed | cancel | after(15 min) | startPrinting | markReady | handOver |
|---|---|---|---|---|---|---|
| **Submitted** | → Paid | → Cancelled | → Cancelled | reject | reject | reject |
| **Paid** | ignore | → Cancelled, refund | n/a | → Printing, if enough paper in stock; else reject | reject | reject |
| **Printing** | ignore | reject (F2) | n/a | reject | → Ready | reject |
| **Ready** | ignore | reject | n/a | reject | reject | → Collected |
| **Collected** | ignore | reject | n/a | reject | reject | reject |
| **Cancelled** | stays Cancelled, refund (F1) | reject | n/a | reject | reject | reject |

n/a в колонці `after(15 min)`: таймер працює лише поки замовлення в стані `Submitted`.

## Findings

| # | Cell | What the table showed | Decision |
|---|---|---|---|
| **F1** | Cancelled × paymentConfirmed | Customer не завершив оплату, замовлення скасувалося за 15 хвилин, а потім Payment Provider підтвердив гроші (відповідь 7b прийшла із запізненням). Без рішення гроші були б списані, а замовлення скасоване. | Стан лишається `Cancelled`, оплата записується й повертається. У діаграму додано перехід `Cancelled → Cancelled : paymentConfirmed / refund the payment`. |
| **F2** | Printing × cancel | Customer дивиться на сторінку, яка застаріла на кілька хвилин, і натискає «скасувати» вже після того, як Operator почав друк. Папір витрачено. | Reject: `409 Conflict`. Код має перевіряти поточний стан у момент зміни, а не той, що бачив Customer. |

## Tests that follow from the model (optional now — you automate at least one in Lab 5)

| Test | Events | Expected | Covers |
|---|---|---|---|
| TC1 | placeOrder, paymentConfirmed, startPrinting, markReady, handOver | Collected | the main path |
| TC2 | placeOrder, startPrinting | reject, стан Submitted | a "reject" cell (BR-2: друк лише після оплати) |
| TC3 | placeOrder, after(15 min), paymentConfirmed | стан Cancelled, оплата повернена | F1 |
| TC4 | placeOrder, paymentConfirmed, startPrinting, cancel | reject, стан Printing | F2 |
