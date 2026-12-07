# Lab 2 — Structure and data

## Class diagram (domain model)

```mermaid
classDiagram
    direction LR
    class Customer {
        name
        email
    }
    class Operator {
        name
    }
    class PrintOrder {
        createdAt
        status : PrintOrderStatus
        /totalPrice
    }
    class PrintItem {
        fileName
        pageCount
        copies
        isColor
        isDoubleSided
    }
    class PaperFormat {
        name
        pricePerPage
        sheetsInStock
    }
    class Payment {
        amount
        paidAt
        transactionNumber
        refundedAt
    }
    class PrintOrderStatus {
        <<enumeration>>
        Submitted
        Paid
        Printing
        Ready
        Collected
        Cancelled
    }
    Customer "1" -- "0..*" PrintOrder : places
    Operator "0..1" -- "0..*" PrintOrder : handles
    PrintOrder "1" *-- "1..*" PrintItem : contains
    PaperFormat "1" -- "0..*" PrintItem : is printed on
    PrintOrder "1" -- "0..1" Payment : is paid by
    PrintOrder ..> PrintOrderStatus
```

How to read it:

- Customer робить будь-яку кількість замовлень; кожне замовлення належить рівно одному Customer.
- Operator обробляє будь-яку кількість замовлень; замовлення має не більше одного Operator (поки друк не почався, його немає).
- Замовлення містить одну або більше позицій друку; позиція належить рівно одному замовленню й зникає разом із ним (композиція).
- На одному форматі паперу друкується будь-яка кількість позицій; позиція друкується на рівно одному форматі.
- Замовлення має нуль або один Payment; Payment належить рівно одному замовленню.
- Композиції між `PrintOrder` і `Payment` немає навмисно: оплата не є частиною замовлення, вона має лишатися в історії, навіть якщо замовлення скасовано й гроші повернуто. Те саме з `Operator`: оператор існує незалежно від замовлень.

A rule that the diagram cannot show: замовлення зі статусом `Paid`, `Printing`, `Ready` або `Collected` має `Payment`, а замовлення зі статусом `Submitted` його не має. Діаграма не пов'язує статус із наявністю оплати.

## ERD

```mermaid
erDiagram
    customers ||--o{ print_orders : places
    operators |o--o{ print_orders : handles
    print_orders ||--|{ print_items : contains
    paper_formats ||--o{ print_items : "is printed on"
    print_orders ||--o| payments : "is paid by"
    customers {
        integer id PK
        text name
        text email UK
    }
    operators {
        integer id PK
        text name
    }
    print_orders {
        integer id PK
        integer customer_id FK
        integer operator_id FK
        text created_at
        text status
    }
    print_items {
        integer id PK
        integer print_order_id FK
        integer paper_format_id FK
        text file_name
        integer page_count
        integer copies
        boolean is_color
        boolean is_double_sided
    }
    paper_formats {
        integer id PK
        text name UK
        real price_per_page
        integer sheets_in_stock
    }
    payments {
        integer id PK
        integer print_order_id FK, UK
        real amount
        text paid_at
        text transaction_number
        text refunded_at
    }
```

## From the class diagram to the ERD

| In the class diagram | In the ERD | Rule used |
|---|---|---|
| class `Customer` | table `customers` | клас стає таблицею; назва у множині й у snake_case |
| `Customer "1" -- "0..*" PrintOrder` | `print_orders.customer_id` FK | один-до-багатьох: зовнішній ключ на боці «багато» |
| `Operator "0..1" -- "0..*" PrintOrder` | `print_orders.operator_id` FK, може бути порожнім | один-до-багатьох; кратність `0..1` робить ключ необов'язковим |
| `PrintOrder "1" *-- "1..*" PrintItem` | `print_items.print_order_id` FK | композиція відображається як один-до-багатьох |
| `PaperFormat "1" -- "0..*" PrintItem` | `print_items.paper_format_id` FK | один-до-багатьох: зовнішній ключ на боці «багато» |
| `PrintOrder "1" -- "0..1" Payment` | `payments.print_order_id` FK, UK | кожна оплата належить рівно одному замовленню, тому ключ у `payments`; унікальність (UK) не дає двох оплат на одне замовлення |
| `status : PrintOrderStatus` | `print_orders.status` text | перелік (enum) стає текстовою колонкою з фіксованим списком значень |
| `isColor`, `copies`, `pageCount` | `print_items.is_color`, `copies`, `page_count` | атрибут стає колонкою з типом |
| `/totalPrice` | нічого | похідний атрибут не зберігається: його обчислює запит |

**A rule the ERD cannot express — and where it will be enforced:**

- Замовлення має принаймні одну позицію друку (`1..*`): зовнішній ключ не вміє сказати «хоча б одна». Перевіряється в коді, в одній транзакції зі створенням замовлення.
- Замовлення зі статусом `Paid`, `Printing`, `Ready` або `Collected` має `Payment`: ключі не пов'язують статус з оплатою. Перевіряється в коді, у переході `Submitted` → `Paid`.
- `status` приймає лише шість значень (`Submitted`, `Paid`, `Printing`, `Ready`, `Collected`, `Cancelled`): перевіряється в базі через `CHECK`.
- `copies` і `page_count` не менші за 1: перевіряється в базі через `CHECK`.
