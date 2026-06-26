# VoltGrid - Security Architecture & Threat Model

## 1. Security Overview & Defense-in-Depth
VoltGrid incorporates defensive security at every tier of the application. It aligns with OWASP Top 10 standards to eliminate common vulnerabilities including injection, broken access control, insecure design, and cryptographic failures.

---

## 2. Threat Modeling & Safeguards

### 2.1 Broken Object Level Authorization (BOLA) & IDOR
- **Risk:** User A attempts to view or modify User B's cart or orders by altering primary keys.
- **Safeguard:**
  - `Cart` endpoints are never keyed by an arbitrary ID in URL params; they are strictly derived from `request.user.cart`.
  - `Order` endpoints use UUIDv4 identifiers, and the QuerySet is filtered unconditionally:
    ```python
    def get_queryset(self):
        return Order.objects.filter(user=self.request.user)
    ```
  - Unauthenticated access to private resources returns `401 Unauthorized`.

### 2.2 Client-Side Price Tampering
- **Risk:** A malicious actor modifies product prices or cart totals in the browser payload.
- **Safeguard:**
  - The checkout serializer does NOT accept price or line total inputs.
  - Line totals are computed dynamically from `Product.objects.select_for_update()` inside `transaction.atomic()`.

### 2.3 Race Conditions & Double-Spending / Overselling
- **Risk:** Two users concurrently buy the last unit of a product.
- **Safeguard:**
  - Database-level row locking with `select_for_update()` prevents simultaneous read-modify-write cycles.
  - Transactions rollback automatically if stock is insufficient.

### 2.4 Cryptographic Token Handling & Revocation
- **JWT Lifetimes:** 15-minute access token limit limits exposure if leaked.
- **Blacklisting:** The SimpleJWT token blacklist records revoked refresh tokens upon user logout (`/api/auth/logout/`), preventing reuse.
- **Password Hashing:** Django PBKDF2 with SHA256 (default > 720,000 iterations).

### 2.5 Scoped Rate Limiting (Anti-Abuse / Brute-Force)
- Auth endpoints (`/api/auth/login/`, `/api/auth/register/`) are throttled at 5 requests/minute per IP address.
- Checkout creation is throttled at 30 requests/minute.
- General catalog reads are throttled at 120-300 requests/minute.

### 2.6 Cross-Origin Resource Sharing (CORS) & Injection Protection
- `django-cors-headers` restricts origins strictly to authorized frontend domains.
- Parameterized SQL queries via Django ORM eliminate SQL injection.
- Serializer validation sanitizes and strips unexpected fields.
- Content-Security-Policy and standard secure HTTP headers are configured.

---

## 3. Secret Management & Zero-Leak Policy
- Absolutely NO secrets (API keys, passwords, database credentials) are hardcoded in the codebase.
- Development templates (`backend/.env.example` and `frontend/.env.example`) provide dummy placeholder references.
- `.gitignore` rigorously ignores `.env`, `*.key`, `*.pem`, and environment configurations.
