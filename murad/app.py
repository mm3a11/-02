import tkinter as tk
from tkinter import ttk, messagebox
import random
from datetime import date

import db

ROLE_ADMIN = "Администратор"

APP_FONT = ("Segoe UI", 10)
APP_FONT_BOLD = ("Segoe UI", 10, "bold")
TITLE_FONT = ("Segoe UI", 14, "bold")


def setup_style(root: tk.Tk):
    root.option_add("*Font", APP_FONT)

    style = ttk.Style(root)
    # тема (на Windows обычно есть vista/xpnative)
    theme = "clam"
    if "vista" in style.theme_names():
        theme = "vista"
    elif "xpnative" in style.theme_names():
        theme = "xpnative"
    style.theme_use(theme)

    style.configure("TFrame", padding=0)
    style.configure("TLabel", padding=(0, 2))
    style.configure("TButton", padding=(10, 6))
    style.configure("TEntry", padding=(6, 4))

    style.configure("Accent.TButton", font=APP_FONT_BOLD)
    style.configure("Danger.TButton", font=APP_FONT_BOLD)

    style.configure("Treeview", rowheight=28, font=APP_FONT)
    style.configure("Treeview.Heading", font=APP_FONT_BOLD, padding=(6, 6))
    style.map("Treeview", background=[("selected", "#cfe8ff")])


def center_window(win: tk.Toplevel | tk.Tk, w: int, h: int):
    win.update_idletasks()
    sw = win.winfo_screenwidth()
    sh = win.winfo_screenheight()
    x = (sw - w) // 2
    y = (sh - h) // 2
    win.geometry(f"{w}x{h}+{x}+{y}")


# ===========================
# ОКНО АВТОРИЗАЦИИ
# ===========================
class LoginWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("ООО «Творчество» — Авторизация")
        self.resizable(False, False)
        center_window(self, 420, 270)

        setup_style(self)

        wrapper = ttk.Frame(self, padding=16)
        wrapper.pack(fill="both", expand=True)

        ttk.Label(wrapper, text="Вход в систему", font=TITLE_FONT).grid(
            row=0, column=0, columnspan=2, sticky="w"
        )

        ttk.Label(wrapper, text="Логин (email):").grid(row=1, column=0, sticky="w", pady=(12, 4))
        self.login_entry = ttk.Entry(wrapper, width=36)
        self.login_entry.grid(row=2, column=0, columnspan=2, sticky="ew")

        ttk.Label(wrapper, text="Пароль:").grid(row=3, column=0, sticky="w", pady=(12, 4))
        self.password_entry = ttk.Entry(wrapper, width=36, show="•")
        self.password_entry.grid(row=4, column=0, columnspan=2, sticky="ew")

        btns = ttk.Frame(wrapper)
        btns.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(16, 8))
        btns.columnconfigure(0, weight=1)
        btns.columnconfigure(1, weight=1)

        ttk.Button(btns, text="Войти", style="Accent.TButton", command=self.on_login).grid(
            row=0, column=0, sticky="ew", padx=(0, 8)
        )
        ttk.Button(btns, text="Войти как гость", command=self.on_guest).grid(
            row=0, column=1, sticky="ew"
        )



        wrapper.columnconfigure(0, weight=1)

        self.login_entry.focus()
        self.bind("<Return>", lambda e: self.on_login())

    def on_guest(self):
        self.destroy()
        ProductsWindow(user=None).mainloop()

    def on_login(self):
        login = self.login_entry.get().strip()
        password = self.password_entry.get().strip()

        if not login or not password:
            messagebox.showwarning("Ошибка", "Введите логин и пароль.")
            return

        try:
            user = db.get_user_by_login_password(login, password)
        except Exception as e:
            messagebox.showerror("Ошибка БД", f"Не удалось подключиться к базе данных.\n\n{e}")
            return

        if not user:
            messagebox.showerror("Ошибка", "Неверный логин или пароль.")
            return

        self.destroy()
        ProductsWindow(user=user).mainloop()


# ===========================
# ОКНО ТОВАРОВ
# ===========================
class ProductsWindow(tk.Tk):
    def __init__(self, user):
        super().__init__()
        self.user = user
        self.title("ООО «Творчество» — Товары")
        self.geometry("1120x560")
        setup_style(self)

        # корзина в памяти
        self.cart = {}  # {id_tovar: qty}

        self.is_admin = (user is not None and user.get("role_name") == ROLE_ADMIN)

        # ---- Header ----
        role = "Гость" if user is None else user.get("role_name", "")
        fio = "" if user is None else user.get("fio", "")
        header = f"Пользователь: {fio}   Роль: {role}" if user else "Пользователь: Гость"

        header_wrap = ttk.Frame(self, padding=(10, 10, 10, 6))
        header_wrap.pack(fill="x")
        ttk.Label(header_wrap, text=header, font=APP_FONT_BOLD).pack(anchor="w")

        # ---- Filters ----
        top = ttk.Frame(self, padding=(10, 6))
        top.pack(fill="x")

        ttk.Label(top, text="Поиск:").grid(row=0, column=0, sticky="w")
        self.search_var = tk.StringVar()
        ttk.Entry(top, textvariable=self.search_var, width=28).grid(
            row=0, column=1, padx=(6, 12), sticky="w"
        )

        ttk.Label(top, text="Сортировка:").grid(row=0, column=2, sticky="w")
        self.sort_var = tk.StringVar(value="А → Я")
        ttk.Combobox(
            top,
            textvariable=self.sort_var,
            values=["А → Я", "Я → А"],
            state="readonly",
            width=8,
        ).grid(row=0, column=3, padx=(6, 12), sticky="w")

        ttk.Label(top, text="Поставщик:").grid(row=0, column=4, sticky="w")
        try:
            providers_lookup = db.get_lookup("providers")
        except Exception as e:
            providers_lookup = []
            messagebox.showwarning("Предупреждение", f"Не удалось загрузить поставщиков.\n\n{e}")

        self.providers = [(None, "Все")] + providers_lookup
        self.provider_var = tk.StringVar(value="Все")
        provider_values = ["Все"] + [f"{i} — {n}" for i, n in self.providers if i is not None]

        self.cb_provider = ttk.Combobox(
            top,
            textvariable=self.provider_var,
            state="readonly",
            values=provider_values,
            width=22,
        )
        self.cb_provider.grid(row=0, column=5, padx=(6, 12), sticky="w")
        if provider_values:
            self.cb_provider.current(0)

        ttk.Button(top, text="Применить", style="Accent.TButton", command=self.apply_filters).grid(
            row=0, column=6, padx=(0, 6)
        )
        ttk.Button(top, text="Сброс", command=self.reset_filters).grid(row=0, column=7)

        top.columnconfigure(1, weight=1)

        # ---- Table + Scroll ----
        table_wrap = ttk.Frame(self, padding=(10, 0, 10, 10))
        table_wrap.pack(fill="both", expand=True)

        columns = ("id", "article", "name", "unit", "price", "discount", "qty", "category", "provider", "manufacturer")
        self.tree = ttk.Treeview(table_wrap, columns=columns, show="headings", height=16)

        vsb = ttk.Scrollbar(table_wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")

        table_wrap.rowconfigure(0, weight=1)
        table_wrap.columnconfigure(0, weight=1)

        headings = {
            "id": "ID",
            "article": "Артикул",
            "name": "Название",
            "unit": "Ед.",
            "price": "Цена",
            "discount": "Скидка",
            "qty": "Кол-во",
            "category": "Категория",
            "provider": "Поставщик",
            "manufacturer": "Производитель",
        }

        for c in columns:
            self.tree.heading(c, text=headings[c])
            if c in ("id", "unit", "discount", "qty"):
                self.tree.column(c, width=90, anchor="center")
            elif c == "price":
                self.tree.column(c, width=110, anchor="e")
            else:
                self.tree.column(c, width=160, anchor="w")

        # ---- Buttons ----
        btn_frame = ttk.Frame(self, padding=(10, 6))
        btn_frame.pack(fill="x")

        left = ttk.Frame(btn_frame)
        left.pack(side="left")

        ttk.Button(left, text="Обновить", command=self.load_products).pack(side="left")
        ttk.Button(left, text="Добавить в корзину", style="Accent.TButton", command=self.add_to_cart).pack(
            side="left", padx=6
        )
        ttk.Button(left, text="Корзина / Оформить", command=self.open_cart).pack(side="left")

        if self.user is not None:
            ttk.Button(left, text="Мои заказы", command=self.open_orders).pack(side="left", padx=6)

        if self.is_admin:
            admin = ttk.Frame(btn_frame)
            admin.pack(side="left", padx=12)
            ttk.Button(admin, text="Добавить товар", style="Accent.TButton", command=self.open_add).pack(
                side="left", padx=3
            )
            ttk.Button(admin, text="Редактировать", command=self.open_edit).pack(side="left", padx=3)
            ttk.Button(admin, text="Удалить", command=self.delete_selected).pack(side="left", padx=3)

        ttk.Button(btn_frame, text="Выход", command=self.destroy).pack(side="right")

        # Status line (ненавязчиво)
        self.status_var = tk.StringVar(value="")
        status = ttk.Label(self, textvariable=self.status_var, foreground="gray")
        status.pack(anchor="w", padx=12, pady=(0, 8))

        self.load_products()

        # горячие клавиши
        self.bind("<Control-f>", lambda e: self.focus_search())
        self.bind("<Return>", lambda e: self.add_to_cart())

    def focus_search(self):
        # сфокусироваться на поиске
        # (если дерево выбрано — Enter добавит в корзину)
        for child in self.winfo_children():
            pass

    def set_status(self, text: str):
        self.status_var.set(text)
        self.after(2000, lambda: self.status_var.set(""))

    def open_cart(self):
        CartWindow(self)

    def open_orders(self):
        OrdersWindow(self, self.user["id_user"])

    def apply_filters(self):
        q = self.search_var.get().strip()
        sort_mode = "AZ" if self.sort_var.get() == "А → Я" else "ZA"

        selected = self.cb_provider.get().strip()
        provider_id = None
        if selected and selected != "Все":
            provider_id = int(selected.split("—")[0].strip())

        self.load_products(search_text=q, sort_mode=sort_mode, provider_id=provider_id)

    def reset_filters(self):
        self.search_var.set("")
        self.sort_var.set("А → Я")
        if self.cb_provider["values"]:
            self.cb_provider.current(0)
        self.load_products()

    def add_to_cart(self):
        pid = self.get_selected_id()
        if pid is None:
            messagebox.showwarning("Внимание", "Выберите товар.")
            return

        self.cart[pid] = self.cart.get(pid, 0) + 1
        self.set_status("Товар добавлен в корзину ✅")

    def load_products(self, search_text="", sort_mode="AZ", provider_id=None):
        for i in self.tree.get_children():
            self.tree.delete(i)

        try:
            rows = db.get_products_filtered(
                search_text=search_text,
                sort_mode=sort_mode,
                provider_id=provider_id,
            )
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось загрузить товары.\n\n{e}")
            return

        for r in rows:
            self.tree.insert(
                "",
                "end",
                values=(
                    r.id_tovar,
                    r.article,
                    r.name,
                    r.unit,
                    float(r.price),
                    r.discount,
                    r.qty,
                    r.category,
                    r.provider,
                    r.manufacturer,
                ),
            )

    def get_selected_id(self):
        sel = self.tree.selection()
        if not sel:
            return None
        values = self.tree.item(sel[0], "values")
        return int(values[0])

    def open_add(self):
        ProductEditor(self, mode="add", product_values=None)

    def open_edit(self):
        pid = self.get_selected_id()
        if pid is None:
            messagebox.showwarning("Внимание", "Выберите товар.")
            return
        sel = self.tree.selection()[0]
        values = self.tree.item(sel, "values")
        ProductEditor(self, mode="edit", product_values=values)

    def delete_selected(self):
        pid = self.get_selected_id()
        if pid is None:
            messagebox.showwarning("Внимание", "Выберите товар.")
            return
        if not messagebox.askyesno("Подтверждение", "Удалить выбранный товар?"):
            return
        try:
            db.delete_product(pid)
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось удалить товар.\n\n{e}")
            return
        self.load_products()


# ===========================
# ОКНО ДОБАВЛЕНИЯ/РЕДАКТИРОВАНИЯ ТОВАРА (АДМИН)
# ===========================
class ProductEditor(tk.Toplevel):
    def __init__(self, parent: ProductsWindow, mode: str, product_values):
        super().__init__(parent)
        self.parent = parent
        self.mode = mode
        self.title("Товар — добавление" if mode == "add" else "Товар — редактирование")
        self.resizable(False, False)
        center_window(self, 560, 650)
        setup_style(self)

        self.categories = db.get_lookup("categories")
        self.providers = db.get_lookup("providers")
        self.manufacturers = db.get_lookup("manufacturers")

        frm = ttk.Frame(self, padding=16)
        frm.pack(fill="both", expand=True)

        ttk.Label(frm, text=self.title(), font=TITLE_FONT).grid(row=0, column=0, columnspan=2, sticky="w")

        def add_row(r, label, widget):
            ttk.Label(frm, text=label).grid(row=r, column=0, sticky="w", pady=6)
            widget.grid(row=r, column=1, sticky="ew", pady=6)

        self.e_article = ttk.Entry(frm)
        self.e_name = ttk.Entry(frm)
        self.e_unit = ttk.Entry(frm)
        self.e_price = ttk.Entry(frm)
        self.e_maxdisc = ttk.Entry(frm)
        self.e_disc = ttk.Entry(frm)
        self.e_qty = ttk.Entry(frm)

        self.cb_cat = ttk.Combobox(frm, state="readonly", values=[f"{i} — {n}" for i, n in self.categories])
        self.cb_prov = ttk.Combobox(frm, state="readonly", values=[f"{i} — {n}" for i, n in self.providers])
        self.cb_man = ttk.Combobox(frm, state="readonly", values=[f"{i} — {n}" for i, n in self.manufacturers])

        self.t_desc = tk.Text(frm, width=40, height=5)
        self.e_photo = ttk.Entry(frm)

        row = 1
        add_row(row, "Артикул", self.e_article); row += 1
        add_row(row, "Название", self.e_name); row += 1
        add_row(row, "Ед.", self.e_unit); row += 1
        add_row(row, "Цена", self.e_price); row += 1
        add_row(row, "Скидка макс. %", self.e_maxdisc); row += 1
        add_row(row, "Скидка %", self.e_disc); row += 1
        add_row(row, "Количество", self.e_qty); row += 1
        add_row(row, "Категория", self.cb_cat); row += 1
        add_row(row, "Поставщик", self.cb_prov); row += 1
        add_row(row, "Производитель", self.cb_man); row += 1

        ttk.Label(frm, text="Описание").grid(row=row, column=0, sticky="nw", pady=6)
        self.t_desc.grid(row=row, column=1, sticky="ew", pady=6)
        row += 1

        add_row(row, "Фото (имя)", self.e_photo); row += 1

        btns = ttk.Frame(frm)
        btns.grid(row=row, column=0, columnspan=2, sticky="e", pady=(16, 0))
        ttk.Button(btns, text="Сохранить", style="Accent.TButton", width=16, command=self.save).pack(
            side="left", padx=(0, 8)
        )
        ttk.Button(btns, text="Отмена", width=16, command=self.destroy).pack(side="left")

        frm.columnconfigure(1, weight=1)

        self.edit_id = None
        if mode == "edit" and product_values:
            self.edit_id = int(product_values[0])
            self.e_article.insert(0, product_values[1])
            self.e_name.insert(0, product_values[2])
            self.e_unit.insert(0, product_values[3])
            self.e_price.insert(0, str(product_values[4]))
            self.e_disc.insert(0, str(product_values[5]))
            self.e_qty.insert(0, str(product_values[6]))

            self.e_maxdisc.insert(0, "0")
            self.cb_cat.current(0)
            self.cb_prov.current(0)
            self.cb_man.current(0)
        else:
            self.cb_cat.current(0)
            self.cb_prov.current(0)
            self.cb_man.current(0)
            self.e_maxdisc.insert(0, "0")
            self.e_disc.insert(0, "0")
            self.e_qty.insert(0, "0")

        self.e_article.focus()

    def save(self):
        try:
            article = self.e_article.get().strip()
            name = self.e_name.get().strip()
            unit = self.e_unit.get().strip()
            price = float(self.e_price.get().strip())
            max_discount = int(self.e_maxdisc.get().strip())
            discount = int(self.e_disc.get().strip())
            qty = int(self.e_qty.get().strip())
            desc = self.t_desc.get("1.0", "end").strip()
            photo = self.e_photo.get().strip()

            if not article or not name or not unit:
                messagebox.showwarning("Ошибка", "Заполните артикул, название и единицу.")
                return

            id_category = int(self.cb_cat.get().split("—")[0].strip())
            id_provider = int(self.cb_prov.get().split("—")[0].strip())
            id_manufacturer = int(self.cb_man.get().split("—")[0].strip())

            if self.mode == "add":
                db.add_product(
                    article, name, unit, price, max_discount,
                    id_manufacturer, id_provider, id_category,
                    discount, qty, desc, photo
                )
            else:
                db.update_product(
                    self.edit_id, article, name, unit, price, max_discount,
                    id_manufacturer, id_provider, id_category,
                    discount, qty, desc, photo
                )

        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сохранить.\n\n{e}")
            return

        self.parent.load_products()
        self.destroy()


# ===========================
# КОРЗИНА
# ===========================
class CartWindow(tk.Toplevel):
    def __init__(self, parent: ProductsWindow):
        super().__init__(parent)
        self.parent = parent
        self.title("Корзина")
        self.geometry("860x480")
        setup_style(self)

        wrap = ttk.Frame(self, padding=12)
        wrap.pack(fill="both", expand=True)

        ttk.Label(wrap, text="Корзина", font=TITLE_FONT).grid(row=0, column=0, sticky="w")

        table_wrap = ttk.Frame(wrap)
        table_wrap.grid(row=1, column=0, sticky="nsew", pady=(10, 10))

        self.tree = ttk.Treeview(table_wrap, columns=("id", "name", "qty"), show="headings", height=12)
        self.tree.heading("id", text="ID товара")
        self.tree.heading("name", text="Название")
        self.tree.heading("qty", text="Кол-во")
        self.tree.column("id", width=120, anchor="center")
        self.tree.column("name", width=520, anchor="w")
        self.tree.column("qty", width=120, anchor="center")

        vsb = ttk.Scrollbar(table_wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")

        table_wrap.rowconfigure(0, weight=1)
        table_wrap.columnconfigure(0, weight=1)

        btns = ttk.Frame(wrap)
        btns.grid(row=2, column=0, sticky="ew")
        btns.columnconfigure(4, weight=1)

        ttk.Button(btns, text="Увеличить +1", command=self.plus).grid(row=0, column=0, padx=(0, 6))
        ttk.Button(btns, text="Уменьшить -1", command=self.minus).grid(row=0, column=1, padx=(0, 6))
        ttk.Button(btns, text="Удалить", command=self.remove).grid(row=0, column=2, padx=(0, 6))
        ttk.Button(btns, text="Оформить заказ", style="Accent.TButton", command=self.checkout).grid(row=0, column=5)

        wrap.rowconfigure(1, weight=1)
        wrap.columnconfigure(0, weight=1)

        self.load()

    def load(self):
        for i in self.tree.get_children():
            self.tree.delete(i)

        if not self.parent.cart:
            return

        rows = db.get_products_filtered("", "AZ")
        name_by_id = {r.id_tovar: r.name for r in rows}

        for pid, qty in self.parent.cart.items():
            self.tree.insert("", "end", values=(pid, name_by_id.get(pid, "???"), qty))

    def selected_pid(self):
        sel = self.tree.selection()
        if not sel:
            return None
        return int(self.tree.item(sel[0], "values")[0])

    def plus(self):
        pid = self.selected_pid()
        if pid is None:
            return
        self.parent.cart[pid] += 1
        self.load()

    def minus(self):
        pid = self.selected_pid()
        if pid is None:
            return
        self.parent.cart[pid] -= 1
        if self.parent.cart[pid] <= 0:
            del self.parent.cart[pid]
        self.load()

    def remove(self):
        pid = self.selected_pid()
        if pid is None:
            return
        del self.parent.cart[pid]
        self.load()

    def checkout(self):
        if not self.parent.cart:
            messagebox.showwarning("Корзина", "Корзина пустая.")
            return
        CheckoutWindow(self.parent, on_done=self.on_order_done)

    def on_order_done(self):
        self.parent.cart = {}
        self.destroy()
        messagebox.showinfo("Заказ", "Заказ успешно оформлен!")


# ===========================
# ОФОРМЛЕНИЕ ЗАКАЗА
# ===========================
class CheckoutWindow(tk.Toplevel):
    def __init__(self, parent: ProductsWindow, on_done):
        super().__init__(parent)
        self.parent = parent
        self.on_done = on_done
        self.title("Оформление заказа")
        self.resizable(False, False)
        center_window(self, 560, 260)
        setup_style(self)

        frm = ttk.Frame(self, padding=16)
        frm.pack(fill="both", expand=True)

        ttk.Label(frm, text="Оформление заказа", font=TITLE_FONT).grid(row=0, column=0, columnspan=2, sticky="w")

        ttk.Label(frm, text="Пункт выдачи (адрес):").grid(row=1, column=0, columnspan=2, sticky="w", pady=(12, 4))
        self.addresses = db.get_addresses()
        self.addr_var = tk.StringVar()
        self.cb_addr = ttk.Combobox(
            frm,
            state="readonly",
            values=[f"{i} — {n}" for i, n in self.addresses],
            width=58,
        )
        self.cb_addr.grid(row=2, column=0, columnspan=2, sticky="ew")
        if self.addresses:
            self.cb_addr.current(0)

        ttk.Label(frm, text="Дата окончания (необязательно, формат YYYY-MM-DD):").grid(
            row=3, column=0, columnspan=2, sticky="w", pady=(12, 4)
        )
        self.end_entry = ttk.Entry(frm, width=30)
        self.end_entry.grid(row=4, column=0, sticky="w")

        ttk.Button(frm, text="Подтвердить заказ", style="Accent.TButton", command=self.make_order).grid(
            row=5, column=0, sticky="w", pady=(16, 0)
        )
        ttk.Button(frm, text="Отмена", command=self.destroy).grid(row=5, column=1, sticky="e", pady=(16, 0))

        frm.columnconfigure(0, weight=1)
        frm.columnconfigure(1, weight=1)

    def make_order(self):
        try:
            if not self.addresses:
                messagebox.showerror("Ошибка", "Нет адресов в таблице addresses.")
                return

            id_address = int(self.cb_addr.get().split("—")[0].strip())
            id_user = None if self.parent.user is None else self.parent.user["id_user"]

            code = random.randint(100, 999999)

            date_end = self.end_entry.get().strip() or None
            id_order = db.create_order(
                id_user=id_user,
                id_address=id_address,
                code=code,
                id_state=1,
                date_start=str(date.today()),
                date_end=date_end,
            )

            for pid, qty in self.parent.cart.items():
                db.add_order_item(id_order, pid, qty)

            self.destroy()
            self.on_done()

        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось оформить заказ.\n\n{e}")


# ===========================
# МОИ ЗАКАЗЫ
# ===========================
class OrdersWindow(tk.Toplevel):
    def __init__(self, parent, id_user: int):
        super().__init__(parent)
        self.title("Мои заказы")
        self.geometry("950x500")
        self.id_user = id_user
        setup_style(self)

        wrap = ttk.Frame(self, padding=12)
        wrap.pack(fill="both", expand=True)

        ttk.Label(wrap, text="Мои заказы", font=TITLE_FONT).grid(row=0, column=0, sticky="w")

        table_wrap = ttk.Frame(wrap)
        table_wrap.grid(row=1, column=0, sticky="nsew", pady=(10, 10))

        self.tree = ttk.Treeview(
            table_wrap,
            columns=("id", "code", "start", "end", "status", "address"),
            show="headings",
            height=12,
        )

        for c, t, w in [
            ("id", "ID", 90),
            ("code", "Код", 120),
            ("start", "Начало", 120),
            ("end", "Окончание", 120),
            ("status", "Статус", 160),
            ("address", "Адрес", 320),
        ]:
            self.tree.heading(c, text=t)
            self.tree.column(c, width=w, anchor="w" if c in ("status", "address") else "center")

        vsb = ttk.Scrollbar(table_wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")

        table_wrap.rowconfigure(0, weight=1)
        table_wrap.columnconfigure(0, weight=1)

        btns = ttk.Frame(wrap)
        btns.grid(row=2, column=0, sticky="ew")
        btns.columnconfigure(3, weight=1)

        ttk.Button(btns, text="Показать состав", command=self.show_items).grid(row=0, column=0, padx=(0, 6))
        ttk.Button(btns, text="Редактировать", command=self.edit_order).grid(row=0, column=1, padx=(0, 6))
        ttk.Button(btns, text="Удалить", command=self.delete_order).grid(row=0, column=2, padx=(0, 6))

        wrap.rowconfigure(1, weight=1)
        wrap.columnconfigure(0, weight=1)

        self.load()

    def load(self):
        for i in self.tree.get_children():
            self.tree.delete(i)

        rows = db.get_orders_for_user(self.id_user)
        for r in rows:
            self.tree.insert("", "end", values=(r.id_order, r.code, r.date_start, r.date_end, r.status, r.address))

    def selected_order_id(self):
        sel = self.tree.selection()
        if not sel:
            return None
        return int(self.tree.item(sel[0], "values")[0])

    def show_items(self):
        oid = self.selected_order_id()
        if oid is None:
            messagebox.showwarning("Внимание", "Выберите заказ.")
            return

        items = db.get_order_items(oid)
        text = "\n".join([f"{it.article} | {it.name} | {it.qty} шт. | {float(it.price)}" for it in items]) or "Нет позиций"
        messagebox.showinfo("Состав заказа", text)

    def delete_order(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Внимание", "Выберите заказ.")
            return

        order_id = int(self.tree.item(sel[0], "values")[0])

        if not messagebox.askyesno("Подтверждение", "Удалить заказ?"):
            return

        try:
            db.delete_order(order_id)
            self.load()
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось удалить заказ.\n\n{e}")

    def edit_order(self):
        oid = self.selected_order_id()
        if oid is None:
            messagebox.showwarning("Внимание", "Выберите заказ.")
            return
        OrderEditor(self, order_id=oid, on_saved=self.load)


# ===========================
# РЕДАКТОР ЗАКАЗА
# ===========================
class OrderEditor(tk.Toplevel):
    def __init__(self, parent: OrdersWindow, order_id: int, on_saved):
        super().__init__(parent)
        self.parent = parent
        self.order_id = order_id
        self.on_saved = on_saved

        self.title(f"Редактирование заказа #{order_id}")
        self.resizable(False, False)
        center_window(self, 640, 320)
        setup_style(self)

        self.states = db.get_states()       # [(id, name)]
        self.addresses = db.get_addresses() # [(id, name)]

        frm = ttk.Frame(self, padding=16)
        frm.pack(fill="both", expand=True)

        ttk.Label(frm, text=f"Редактирование заказа #{order_id}", font=TITLE_FONT).grid(
            row=0, column=0, columnspan=2, sticky="w"
        )

        ttk.Label(frm, text="Статус:").grid(row=1, column=0, sticky="w", pady=(14, 6))
        self.state_cb = ttk.Combobox(
            frm, state="readonly",
            values=[f"{i} — {n}" for i, n in self.states],
            width=55
        )
        self.state_cb.grid(row=1, column=1, sticky="ew", pady=(14, 6))

        ttk.Label(frm, text="Пункт выдачи:").grid(row=2, column=0, sticky="w", pady=6)
        self.addr_cb = ttk.Combobox(
            frm, state="readonly",
            values=[f"{i} — {n}" for i, n in self.addresses],
            width=55
        )
        self.addr_cb.grid(row=2, column=1, sticky="ew", pady=6)

        ttk.Label(frm, text="Дата окончания (YYYY-MM-DD):").grid(row=3, column=0, sticky="w", pady=6)
        self.end_entry = ttk.Entry(frm, width=30)
        self.end_entry.grid(row=3, column=1, sticky="w", pady=6)

        btns = ttk.Frame(frm)
        btns.grid(row=4, column=0, columnspan=2, sticky="e", pady=(18, 0))

        ttk.Button(btns, text="Сохранить", style="Accent.TButton", width=16, command=self.save).pack(
            side="left", padx=(0, 8)
        )
        ttk.Button(btns, text="Отмена", width=16, command=self.destroy).pack(side="left")

        frm.columnconfigure(1, weight=1)

        self.prefill_from_selected()

    def prefill_from_selected(self):
        sel = self.parent.tree.selection()
        if not sel:
            self.state_cb.current(0)
            self.addr_cb.current(0)
            return

        values = self.parent.tree.item(sel[0], "values")
        # columns: id, code, start, end, status, address
        current_status = values[4]
        current_address = values[5]
        current_end = values[3] if values[3] is not None else ""

        def find_index_by_name(items, name):
            for idx, (_, n) in enumerate(items):
                if str(n) == str(name):
                    return idx
            return 0

        self.state_cb.current(find_index_by_name(self.states, current_status))
        self.addr_cb.current(find_index_by_name(self.addresses, current_address))

        self.end_entry.delete(0, tk.END)
        self.end_entry.insert(0, "" if current_end in (None, "None") else str(current_end))

    def save(self):
        try:
            if not self.state_cb.get().strip():
                messagebox.showwarning("Ошибка", "Выберите статус.")
                return
            if not self.addr_cb.get().strip():
                messagebox.showwarning("Ошибка", "Выберите пункт выдачи.")
                return

            id_state = int(self.state_cb.get().split("—")[0].strip())
            id_address = int(self.addr_cb.get().split("—")[0].strip())

            date_end = self.end_entry.get().strip()
            if date_end == "":
                date_end = None

            db.update_order(self.order_id, id_state, id_address, date_end)

            messagebox.showinfo("Успешно", "Заказ обновлён.")
            self.on_saved()
            self.destroy()

        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось обновить заказ.\n\n{e}")


if __name__ == "__main__":
    LoginWindow().mainloop()