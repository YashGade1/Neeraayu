## ನೀರಾ_ayu – Ayurveda Store

Flask-based Ayurveda e-commerce demo with product browsing, cart, checkout, order tracking, admin view, and WhatsApp-based consultation requests.

### Features
- **Product listing**: Browse Ayurvedic products on the home page, view full details on a dedicated product page.
- **Cart & checkout**: Add to bag, adjust quantities, checkout with address + payment method summary, and see an order confirmation screen.
- **User accounts**: Sign up, log in, log out, and view basic order history and tracking.
- **Admin dashboard**: Simple password-protected admin page listing recent orders.
- **Consultation**: Consultation form that redirects to WhatsApp with a pre-filled message to the Ayurveda support number.

### Tech Stack
- **Backend**: Python, Flask
- **Database**: MySQL (tables for `products`, `users`, `orders`)
- **Frontend**: HTML templates (Jinja2) + CSS in `static/style.css`

### Local Setup
1. **Clone the repo**
   ```bash
   git clone https://github.com/YashGade1/Neeraayu.git
   cd Neeraayu
   ```

2. **Create & activate a virtual environment (recommended)**
   ```bash
   python -m venv .venv
   .venv\Scripts\activate  # Windows
   ```

3. **Install dependencies**
   ```bash
   pip install flask mysql-connector-python python-dotenv requests werkzeug
   ```

4. **Create a MySQL database**
   - Create a database, e.g. `ayurveda_shop`.
   - Create tables roughly matching:
     - `products(id, name, price, image_url, dosha_type, category, description, ...)`
     - `users(id, full_name, email, password, ...)`
     - `orders(id, customer_name, phone, street, taluka, district, state, pincode, total_amount, payment_method, /* optional */ user_id)`

5. **Configure environment (.env)**
   Create a `.env` file in the project root:
   ```env
   FLASK_SECRET_KEY=change_me
   DB_HOST=localhost
   DB_USER=root
   DB_PASSWORD=1234
   DB_NAME=ayurveda_shop

   ADMIN_USERNAME=admin
   ADMIN_PASSWORD=admin123
   ```

### Running the App
```bash
flask run  # or: python app.py
```
Then open `http://127.0.0.1:5000/` in your browser.

### Key URLs
- **Shop**: `/`
- **Cart**: `/cart`
- **Checkout**: `/checkout`
- **Login / Signup**: `/login`, `/signup`
- **Profile & Orders**: `/profile`, `/track_order/<order_id>`
- **Admin**: `/admin/login`, `/admin/orders`
- **Consultation**: `/consultation` (submits to WhatsApp with a pre-filled consultation message)

