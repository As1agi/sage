# Duka AI

## One-Minute Pitch

Duka AI is a multilingual, AI-powered business agent that helps any business operate faster using simple text or voice commands.

Instead of navigating separate systems or filling out multiple forms, a business owner can say or type something like, “Record a sale of 500 shillings,” “Show my payments for today,” or “Send an M-Pesa STK push for 2,000 shillings.” Duka AI understands the request, updates the business records, and makes the next action easy.

Built for real-world use, Duka AI combines conversational AI, payment management, and operational records in one seamless dashboard. It works for retail shops, pharmacies, supermarkets, wholesalers, restaurants, and service businesses—without requiring each business to learn a complex new platform.

Our advantage is simplicity and adaptability:

- **Works with any business:** The agent can be configured around the business type, common products, payment methods, and local terminology.
- **Easy to set up:** Businesses connect their details, add their users or aliases, and begin using the system quickly.
- **Easy to use:** Owners and employees can interact through voice or text in the language and style they already use.
- **Seamless payments:** Duka AI integrates M-Pesa STK push payments through PayHero, with callbacks that update payment status automatically.
- **One operational view:** Sales, expenses, customer payments, payment history, and financial summaries are available in a clear dashboard.
- **Fast deployment:** The web app runs on any modern browser and can be exposed through a secure public URL.

Duka AI does not replace business judgment. It removes repetitive work, reduces manual mistakes, and gives owners more time to serve customers and grow.

---

## Demo Story

> “Imagine a shop owner serving customers during a busy afternoon. She does not stop to open several apps or spreadsheets. She simply tells Duka AI: ‘Record a sale of 500 shillings.’ The transaction appears in the system instantly.

> “When a customer needs to pay, the owner enters the customer details and amount, and Duka AI sends an M-Pesa STK push. The payment status is confirmed through PayHero and recorded automatically.

> “At the end of the day, the owner can ask for the revenue, expenses, profit, or unpaid payments. Duka AI turns everyday conversations into clear business information.”

---

## Problem

Small and medium businesses often rely on memory, notebooks, WhatsApp messages, spreadsheets, or disconnected tools. This creates several challenges:

- Transactions are recorded inconsistently.
- Important payment information is easy to lose.
- Owners spend time finding and entering the same information repeatedly.
- Staff need training for different systems.
- Real-time visibility into cash flow is limited.
- Businesses may not have the budget or technical resources for large enterprise software.

---

## Solution

Duka AI is a flexible business assistant that allows people to run common operations through natural conversation.

The agent turns voice or text into structured actions, including:

- Recording sales and receipts
- Sending M-Pesa payment requests
- Tracking payments and expenses
- Viewing daily, weekly, and monthly performance
- Reviewing customer payment history
- Creating financial PDF reports
- Identifying outstanding or pending transactions

The interface remains simple even as more business capabilities are added.

---

## Why It Is Easy to Integrate

Duka AI is designed around reusable business workflows rather than one rigid industry model.

### 1. Configure the business

The setup captures the business name, type, owner, and operating preferences.

### 2. Configure available workflows

The product can support the same core processes across industries, while each business can customize its labels, customer aliases, payment methods, and terminology.

### 3. Connect payments

PayHero credentials and a public callback URL enable M-Pesa STK push payments. Payment updates are processed by the backend and reflected in the app.

### 4. Start using the agent

Users can immediately use text or voice commands. No specialist coding or extensive staff training is required.

### 5. Expand as needed

Inventory, invoicing, delivery, appointments, payroll, and industry-specific modules can be added as the business grows.

---

## Integrations

### AI

The platform can interpret voice and text and convert user requests into structured business actions.

### Payments

PayHero supports M-Pesa STK push initiation and callback-based payment confirmation.

### Web and Mobile

The responsive web interface works through a browser, making it accessible on phones, tablets, and computers.

### Deployment

The complete application can run behind a public HTTPS tunnel or production hosting service. This makes pilot deployments fast and allows the system to be accessed securely by users on another device.

---

## Core Value

### For business owners

- Faster transaction entry
- Better visibility into income and expenses
- Less manual record keeping
- Fewer missed payments
- Quick financial summaries

### For employees

- An interface that is easy to learn
- Less navigation through complex menus
- A clear, consistent way to record information
- Faster customer payment requests

### For customers

- Familiar M-Pesa payment prompts
- Less waiting for payment instructions
- Clear confirmation of successful transactions

---

## Market Opportunity

Millions of small businesses need digital tools but find traditional enterprise systems too complex or expensive. Duka AI meets these businesses where they are: on a phone, using familiar language, and already relying on M-Pesa.

The platform can begin with one shop and expand into a network of businesses, each with its own setup, workflows, and reporting.

---

## Business Model

Duka AI can scale through:

- Monthly subscriptions for individual businesses
- Tiered plans based on users and transaction volume
- Premium industry modules
- Payment transaction partnerships
- Multi-location business packages
- Setup and onboarding support
- Custom integrations for larger organizations

---

## Competitive Advantage

| Capability | Traditional software | Duka AI |
|---|---|---|
| Learning curve | Menus and forms | Natural voice or text |
| Setup | Often complex | Fast, configurable setup |
| Payment experience | Separate payment tool | Integrated M-Pesa workflow |
| Business coverage | Often industry-specific | Adaptable across industries |
| Information access | Reports and dashboards | Dashboards plus conversational queries |
| Accessibility | Desktop or specialized system | Browser-based, responsive app |

---

## Short Closing Pitch

Duka AI gives every business a simple conversational agent that understands what the owner wants and turns it into real action.

It is easy to configure, easy to use, built around familiar mobile payments, and flexible enough to adapt across industries.

**Duka AI: turn everyday language into business operations.**

---

# ASCII Diagrams

## 1. Overall System and Data Flow

```text
+----------------------+       +-----------------------------+
|  Owner or employee   |       |  Customer phone            |
|  - Browser           |       |  - M-Pesa prompt           |
|  - Mobile / tablet   |       |  - Payment confirmation     |
|  - Desktop           |       +-------------+---------------+
+----------+-----------+                     |
           |                                 | M-Pesa STK prompt
           | Voice or text                   |
           v                                 v
+---------------------------------------------------------------+
|                     Duka AI Web Application                   |
|                                                               |
|  +------------------+      +------------------------------+   |
|  | React Dashboard  |      | Flask API                    |   |
|  | - Payments       | <--> | - Text / voice commands      |   |
|  | - Revenue        |      | - Payment workflows          |   |
|  | - Reports        |      | - Callback handling          |   |
|  +------------------+      +------+-----------+-----------+   |
|                                    |           |               |
+------------------------------------+-----------+---------------+
                                     |           |
                                     |           +----------------+
                                     |                            |
                                     v                            v
                    +--------------------------+       +-------------------+
                    | SQLite Business Records  |       | PayHero API       |
                    | - Payments               |       | - STK push        |
                    | - Ledger                 |       | - Payment status  |
                    | - Customers / aliases    |       +-------------------+
                    | - Claims                 |
                    +--------------------------+
                                     ^
                                     |
                         +-----------+-----------+
                         | Gemini AI Service     |
                         | - Speech transcription|
                         | - Command interpretation|
                         +-----------------------+
```

## 2. Voice or Text Command Flow

```text
+------------------+
| Owner speaks or  |
| types a request  |
+--------+---------+
         |
         v
+------------------------------+
| "Send KES 2,000 to customer" |
+--------+---------------------+
         |
         v
+----------------------+
| Capture microphone or|
| text input           |
+----------+-----------+
           |
           v
+----------------------+
| Gemini transcription |
| and interpretation   |
+----------+-----------+
           |
           v
+------------------------------+
| Structured command:          |
| action = receive_payment     |
| amount = 2000                |
| customer = ...               |
+----------+-------------------+
           |
           v
+----------------------+
| Validate phone and   |
| amount               |
+----------+-----------+
           |
           v
+----------------------+
| Create local payment |
| record               |
+----------+-----------+
           |
           v
+----------------------+
| Execute business     |
| workflow             |
+----------+-----------+
           |
           v
+----------------------+
| Update dashboard,    |
| payment status, and  |
| financial ledger     |
+----------------------+
```

## 3. Incoming M-Pesa STK Push Flow

```text
+------------------+       +------------------+       +-----------------+
| Customer/Owner   |       | Duka AI Backend  |       | PayHero API     |
| Mobile or desktop|       | Flask + SQLite   |       |                 |
+--------+---------+       +--------+---------+       +--------+--------+
         |                          |                          |
         | 1. Enter customer name  |                          |
         | phone and amount        |                          |
         +------------------------->                          |
                                    |                          |
                                    | 2. Validate amount       |
                                    | and Kenyan phone         |
                                    |                          |
                                    | 3. Create payment        |
                                    | record as pending        |
                                    |                          |
                                    | 4. POST STK request      |
                                    +------------------------->|
                                    |                          |
                                    |                          | 5. Trigger M-Pesa
                                    |                          | STK prompt
                                    |                          |
                                    |                          v
                                    |                 +------------------+
                                    |                 | Customer phone   |
                                    |                 | Enter M-Pesa PIN |
                                    |                 +--------+---------+
                                    |                          |
                                    |                          | 6. Customer
                                    |                          | confirms
                                    |                          v
                                    |                 +------------------+
                                    |                 | M-Pesa / PayHero |
                                    |                 +--------+---------+
                                    |                          |
                                    | 7. POST callback         |
                                    |<-------------------------+
                                    |
                                    | 8. Match external
                                    | reference to payment
                                    |
                                    v
                         +------------------------+
                         | SUCCESS                |      | FAILED/CANCELLED
                         | - status = completed   |      | - status = cancelled
                         | - add incoming ledger  |      | - no money received
                         | - update dashboard     |      | - show failure
                         +------------------------+
                                    |
                                    v
                         +------------------------+
                         | Business owner sees    |
                         | confirmed receipt      |
                         +------------------------+
```

## 4. Outgoing M-Pesa Payment Flow

```text
+------------+       +-------------+       +----------+       +----------+
| Supplier / |       | Duka AI     |       | PayHero  |       | M-Pesa   |
| Employee   |       | Backend     |       | API      |       | Network  |
+-----+------+       +------+------+       +----+-----+       +----+-----+
      |                     |                   |                  |
      | 1. Select payment  |                   |                  |
      | and click Pay now  +------------------>|                  |
      |                     |                   |                  |
      |                     | 2. Validate       |                  |
      |                     | pending payment   |                  |
      |                     | and recipient     |                  |
      |                     | phone             |                  |
      |                     |                   |                  |
      |                     | 3. Initiate STK   |                  |
      |                     +------------------>|                  |
      |                     |                   | 4. Send prompt   |
      |                     |                   +----------------->|
      |                     |                   |                  |
      |                     |                   | 5. Confirmation  |
      |                     |<------------------+------------------|
      |                     |                   |                  |
      |                     | 6. Callback       |                  |
      |                     | matches reference |                  |
      |                     |                   |                  |
      |                     | 7. Completed or   |                  |
      |                     | cancelled status  |                  |
      |                     |                   |                  |
      |                     v                   |                  |
      | 8. Dashboard        |                   |                  |
      | shows updated status|                   |                  |
      +---------------------+                   |                  |
```

## 5. Callback Security and Verification Flow

```text
+------------------+
| PayHero callback |
| public HTTPS URL |
+--------+---------+
         |
         v
+------------------------------+
| ngrok / HTTPS gateway        |
| encrypt traffic in transit   |
+--------+---------------------+
         |
         v
+------------------------------+
| Flask callback route         |
| /api/payments/payhero/callback |
+--------+---------------------+
         |
         v
+------------------------------+
| Parse callback payload       |
| - external_reference         |
| - status / result code       |
+--------+---------------------+
         |
         v
+------------------------------+
| Verify reference belongs to  |
| a VoiceDesk payment record   |
+--------+---------------------+
         |
         v
+------------------------------+
| Confirm callback outcome     |
| queued, success or failure   |
+--------+---------------------+
         |
         v
+------------------------------+
| Completed: update payment    |
| and add one ledger entry     |
+------------------------------+
```

## 6. Security Architecture

```text
+--------------------+
| Browser / Mobile   |
+---------+----------+
          |
          | HTTPS
          v
+-------------------------------+
| HTTPS Gateway / ngrok         |
| - TLS encryption              |
| - Public-to-local routing     |
+---------------+---------------+
                |
                v
+---------------------------------------------+
| Duka AI Application                         |
|                                             |
|  [Input validation]                         |
|  - required fields                          |
|  - amount validation                        |
|  - Kenyan phone-number validation           |
|                                             |
|  [Secrets protection]                       |
|  - API keys remain in server .env           |
|  - credentials are not sent to React UI     |
|                                             |
|  [Payment verification]                     |
|  - external_reference matching             |
|  - callback status handling                 |
|                                             |
|  [Logging and request IDs]                  |
|  - troubleshoot API failures                |
|  - avoid exposing API keys in responses     |
+------------------+--------------------------+
                   |
         +---------+---------+
         |                   |
         v                   v
+----------------+  +---------------------------+
| Local SQLite   |  | Third-party APIs          |
| business data  |  | Gemini and PayHero        |
+----------------+  +---------------------------+

                       PRODUCTION HARDENING
+-------------------------------------------------------------+
| - Role-based authentication                                 |
| - Strong session or token security                          |
| - CSRF protection                                           |
| - Rate limiting                                             |
| - Callback signature verification, when supported           |
| - Encrypted secrets and database backups                    |
| - Audit logs and restricted staff permissions               |
| - Production WSGI server and monitored HTTPS hosting        |
+-------------------------------------------------------------+
```

## 7. Integration-Anywhere Architecture

```text
                         +---------------------+
                         | Duka AI Core Engine |
                         |                     |
                         | - AI interpretation |
                         | - Payment workflows |
                         | - Ledger             |
                         | - Reporting          |
                         | - Configuration      |
                         +----------+----------+
                                    |
              +---------------------+---------------------+
              |                     |                     |
              v                     v                     v
     +----------------+    +----------------+    +----------------+
     | Retail shop    |    | Pharmacy       |    | Restaurant     |
     | - Stock terms  |    | - Prescriptions|    | - Tables       |
     | - Till sales   |    | - Suppliers    |    | - Orders       |
     +----------------+    +----------------+    +----------------+
              |                     |                     |
              +---------------------+---------------------+
                                    |
                                    v
                         +---------------------+
                         | Shared configuration|
                         |                     |
                         | Business type       |
                         | Products/services   |
                         | Payment methods     |
                         | Customer aliases    |
                         | Reports / labels    |
                         +---------------------+
                                    |
                                    v
                         +---------------------+
                         | Optional integrations|
                         |                     |
                         | - Inventory         |
                         | - Accounting        |
                         | - SMS / messaging   |
                         | - POS / e-commerce |
                         | - Payroll / HR      |
                         +---------------------+
```
