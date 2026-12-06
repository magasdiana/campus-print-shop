# Lab 1 — Requirements

## Use case diagram

![Use case diagram of Print shop on campus](use-case-diagram.svg)

Source: [use-case-diagram.puml](use-case-diagram.puml)

| Actor | Kind | What they want from the system |
|---|---|---|
| **Customer** | primary, a person | замовити друк, оплатити його і знати, коли замовлення готове |
| **Operator** | primary, a person | обробляти чергу оплачених замовлень і видавати готові |
| **Payment Provider** | supporting, an external system | система використовує його для оплат і повернень коштів  |

## Use case specification: UC1 Place Print Order

| Field | Content |
|---|---|
| **Primary actor** |Customer |
| **Level** | user goal |
| **Precondition** | Customer увійшов у систему. |
| **Success guarantee** | Збережено `PrintOrder` зі статусом *Paid* для цього Customer, з принаймні однією позицією друку. Замовлення стоїть у черзі Operator. |

**Main success scenario**

1. Customer додає файл і задає параметри друку: формат паперу, кольоровість, одно- чи двосторонній друк, кількість копій.
2. System розраховує ціну й показує її Customer.
3. Customer підтверджує замовлення.
4. System перевіряє, що файл не порожній і має підтримуваний формат, а обраний формат паперу є в наявності.
5. System зберігає `PrintOrder` зі статусом *Submitted*.
6. System запитує оплату в Payment Provider.
7. Payment Provider підтверджує оплату.
8. System змінює статус `PrintOrder` на *Paid*, додає його до черги Operator і показує Customer замовлення та його статус.

**Extensions**

- **4a.** Файл порожній або має непідтримуваний формат:
  System повідомляє про це й просить обрати інший файл. Сценарій продовжується з кроку 1.
- **4b.** Обраного формату паперу немає в наявності:
  System повідомляє про це й пропонує інший формат. Сценарій продовжується з кроку 1.
- **7a.** Payment Provider відхилив оплату:
  System залишає `PrintOrder` зі статусом *Submitted* і пропонує повторити оплату. Сценарій продовжується з кроку 6.
- **7b.** Payment Provider не відповідає:
  System залишає `PrintOrder` зі статусом *Submitted* і просить Customer перевірити статус пізніше. Сценарій завершується.
  
**Terms used above.**

- *Print item* (позиція друку) — файл разом із кількістю копій і параметрами друку.
- *Print order* — одна або кілька print items, замовлених разом.
- *Supported file format* — формат файлу, який друкарня вміє друкувати: PDF, DOCX, JPG або PNG.
- *Paper format* — розмір паперу: A4 або A3. Формат *є в наявності*, якщо в друкарні лишився папір цього розміру.
- *Queue of Operator* — усі `PrintOrder` зі статусом *Paid*, які ще не передані в друк.
