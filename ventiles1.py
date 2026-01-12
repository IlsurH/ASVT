import tkinter as tk
from tkinter import ttk, messagebox
from enum import Enum
from itertools import product
import math

# Неоновая цветовая схема
COLORS = {
    'INPUT': '#00FF9D',  # Неоново-зеленый
    'AND': '#00D0FF',  # Неоново-голубой
    'NAND': '#FF0080',  # Неоново-розовый
    'OR': '#FFAA00',  # Неоново-оранжевый
    'NOR': '#C200FF',  # Неоново-фиолетовый
    'NOT': '#FFE500',  # Неоново-желтый
    'XOR': '#00FFE0',  # Неоново-бирюзовый
    'OUTPUT': '#FF2A00',  # Неоново-красный

    'wire_on': '#00FF41',  # Ярко-зеленый
    'wire_off': '#4A4A4A',  # Темно-серый

    'canvas_bg': '#0A0A0A',  # Чёрный фон
    'panel_bg': '#1A1A1A',  # Темно-серый
    'panel_text': '#FFFFFF',

    'selected': '#FFFFFF',  # Белый для выделения
    'gate_outline': '#333333',
    'connector_bg': '#FFFFFF',

    'glow': '#FFFFFF',  # Белый для свечения
    'neon_shadow_1': '#00FF9D33',  # Полупрозрачные тени для свечения
    'neon_shadow_2': '#00FF9D66',
}

GATE_W, GATE_H = 100, 70
CONNECTOR_RADIUS = 10
GRID = 20
GLOW_SIZE = 15  # Размер свечения


class GateType(Enum):
    INPUT = "IN"
    OUTPUT = "OUT"
    AND = "AND"
    NAND = "NAND"
    OR = "OR"
    NOR = "NOR"
    NOT = "NOT"
    XOR = "XOR"


class Gate:
    _id = 0

    def __init__(self, gate_type, x, y):
        Gate._id += 1
        self.type = gate_type
        self.x, self.y = x, y
        self.inputs = 1 if gate_type in (GateType.INPUT, GateType.NOT, GateType.OUTPUT) else 2
        self.in_vals = [0] * self.inputs
        self.out_val = 0
        self.selected = False
        self.canvas_items = []
        self.connector_items = []
        self.glow_items = []  # Новый список для элементов свечения
        self.name = f"{gate_type.value}_{Gate._id}"

    def bbox(self):
        return (self.x - GATE_W // 2, self.y - GATE_H // 2,
                self.x + GATE_W // 2, self.y + GATE_H // 2)

    def get_input_positions(self):
        if self.inputs == 1:
            return [(self.x - GATE_W // 2, self.y)]
        step = GATE_H / (self.inputs + 1)
        return [(self.x - GATE_W // 2, self.y - GATE_H // 2 + step * (i + 1))
                for i in range(self.inputs)]

    def get_output_position(self):
        return (self.x + GATE_W // 2, self.y)

    def contains(self, x, y):
        x0, y0, x1, y1 = self.bbox()
        return x0 <= x <= x1 and y0 <= y <= y1

    def get_connector_at(self, x, y):
        ox, oy = self.get_output_position()
        if math.hypot(x - ox, y - oy) <= CONNECTOR_RADIUS + 5:  # Увеличили область клика
            return ('output', 0, (ox, oy))

        for i, (ix, iy) in enumerate(self.get_input_positions()):
            if math.hypot(x - ix, y - iy) <= CONNECTOR_RADIUS + 5:
                return ('input', i, (ix, iy))

        return None

    def toggle(self):
        if self.type == GateType.INPUT:
            self.out_val = 1 - self.out_val

    def evaluate(self):
        if self.type == GateType.INPUT:
            return
        if self.type == GateType.AND:
            self.out_val = 1 if all(self.in_vals) else 0
        elif self.type == GateType.NAND:
            self.out_val = 0 if all(self.in_vals) else 1
        elif self.type == GateType.OR:
            self.out_val = 1 if any(self.in_vals) else 0
        elif self.type == GateType.NOR:
            self.out_val = 0 if any(self.in_vals) else 1
        elif self.type == GateType.NOT:
            self.out_val = 1 - self.in_vals[0]
        elif self.type == GateType.XOR:
            self.out_val = sum(self.in_vals) % 2
        elif self.type == GateType.OUTPUT:
            self.out_val = self.in_vals[0]


class Connection:
    def __init__(self, source, dest, dest_input):
        self.source = source
        self.dest = dest
        self.dest_input = dest_input
        self.line_item = None
        self.glow_item = None  # Новое поле для свечения провода


class CircuitDesigner:
    def __init__(self, root):
        self.root = root
        self.root.title("NEON Circuit Designer")
        self.root.geometry("1300x750")
        self.root.configure(bg='black')

        self.gates = []
        self.connections = []
        self.selected_gate = None
        self.dragging_gate = None
        self.drag_offset = (0, 0)
        self.pending_connection = None
        self.temp_line = None

        self.create_ui()
        self.bind_events()

    def create_ui(self):
        # Основной контейнер
        main = ttk.Frame(self.root)
        main.pack(fill=tk.BOTH, expand=True, padx=3, pady=3)

        # Левая панель инструментов с неоновым оформлением
        left = tk.Frame(main, bg=COLORS['panel_bg'], width=160,
                        highlightbackground='#333333', highlightthickness=1)
        left.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 3))
        left.pack_propagate(False)

        # Неоновый заголовок
        title_frame = tk.Frame(left, bg=COLORS['panel_bg'])
        title_frame.pack(pady=(20, 30))

        tk.Label(title_frame, text="NEON", bg=COLORS['panel_bg'],
                 fg='#00FF9D', font=('Arial', 24, 'bold')).pack()
        tk.Label(title_frame, text="CIRCUIT", bg=COLORS['panel_bg'],
                 fg='#00D0FF', font=('Arial', 18, 'bold')).pack()
        tk.Label(title_frame, text="DESIGNER", bg=COLORS['panel_bg'],
                 fg='#FF0080', font=('Arial', 14)).pack()

        # Панель элементов с неоновым текстом
        tk.Label(left, text="─" * 20, bg=COLORS['panel_bg'],
                 fg='#555555', font=('Arial', 9)).pack(pady=5)

        tk.Label(left, text="ДОБАВИТЬ:", bg=COLORS['panel_bg'],
                 fg='#00FF9D', font=('Arial', 9, 'bold')).pack(anchor='w', padx=15, pady=(10, 5))

        elements = tk.Frame(left, bg=COLORS['panel_bg'])
        elements.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Неоновые кнопки элементов
        gate_buttons = [
            ("⚡ IN", GateType.INPUT, COLORS['INPUT']),
            ("🔥 OUT", GateType.OUTPUT, COLORS['OUTPUT']),
            ("🌀 AND", GateType.AND, COLORS['AND']),
            ("💥 NAND", GateType.NAND, COLORS['NAND']),
            ("✨ OR", GateType.OR, COLORS['OR']),
            ("⚡ NOR", GateType.NOR, COLORS['NOR']),
            ("🌟 NOT", GateType.NOT, COLORS['NOT']),
            ("💫 XOR", GateType.XOR, COLORS['XOR'])
        ]

        for text, gate_type, color in gate_buttons:
            btn = tk.Button(elements, text=text, bg='#222222', fg=color,
                            font=('Arial', 9, 'bold'), relief=tk.FLAT,
                            command=lambda gt=gate_type: self.add_gate(gt),
                            height=1, width=8, cursor='hand2',
                            activebackground='#333333',
                            activeforeground=color,
                            borderwidth=1,
                            highlightbackground=color,
                            highlightcolor=color,
                            highlightthickness=1)
            btn.pack(pady=3, anchor='w')

        # Разделитель
        tk.Frame(left, bg='#00FF9D', height=1).pack(fill=tk.X, pady=20)

        # Панель управления с неоновыми кнопками
        tk.Label(left, text="УПРАВЛЕНИЕ:", bg=COLORS['panel_bg'],
                 fg='#00D0FF', font=('Arial', 9, 'bold')).pack(anchor='w', padx=15, pady=(5, 5))

        controls = tk.Frame(left, bg=COLORS['panel_bg'])
        controls.pack(fill=tk.X, padx=10, pady=10)

        controls_buttons = [
            ("⚡ СИМУЛЯЦИЯ", self.simulate, '#00FF9D'),
            ("🌀 ТАБЛИЦА", self.show_truth_table, '#00D0FF'),
            ("💥 ОЧИСТИТЬ", self.clear_all, '#FF0080')
        ]

        for text, command, color in controls_buttons:
            btn = tk.Button(controls, text=text, bg='#222222', fg=color,
                            font=('Arial', 8, 'bold'), command=command,
                            height=2, relief=tk.FLAT, cursor='hand2',
                            activebackground='#333333',
                            activeforeground=color,
                            borderwidth=1,
                            highlightbackground=color,
                            highlightcolor=color,
                            highlightthickness=1)
            btn.pack(fill=tk.X, pady=3)

        # Область рисования с черным фоном
        canvas_frame = tk.Frame(main, bg='black')
        canvas_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.canvas = tk.Canvas(canvas_frame, bg=COLORS['canvas_bg'],
                                highlightthickness=1, highlightbackground='#333333')

        # Полосы прокрутки в стиле неон
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("TScrollbar", background='#333333', troughcolor='#1A1A1A',
                        bordercolor='#1A1A1A', arrowcolor='#00FF9D')

        v_scroll = ttk.Scrollbar(canvas_frame, orient=tk.VERTICAL, command=self.canvas.yview)
        h_scroll = ttk.Scrollbar(canvas_frame, orient=tk.HORIZONTAL, command=self.canvas.xview)
        self.canvas.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)

        self.canvas.grid(row=0, column=0, sticky="nsew")
        v_scroll.grid(row=0, column=1, sticky="ns")
        h_scroll.grid(row=1, column=0, sticky="ew")

        canvas_frame.grid_rowconfigure(0, weight=1)
        canvas_frame.grid_columnconfigure(0, weight=1)

        # Неоновый статус бар
        self.status = tk.Label(main, text="⚡ ГОТОВ К РАБОТЕ ⚡", bg='#1A1A1A',
                               fg='#00FF9D', font=('Arial', 9, 'bold'),
                               highlightbackground='#00FF9D', highlightthickness=1)
        self.status.pack(side=tk.BOTTOM, fill=tk.X)

    def bind_events(self):
        self.canvas.bind("<Button-1>", self.on_click)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        self.canvas.bind("<Double-Button-1>", self.on_double_click)
        self.canvas.bind("<Button-3>", self.on_right_click)
        self.root.bind("<Delete>", lambda e: self.delete_selected())

    def add_gate(self, gate_type):
        x, y = 400, 300
        if self.canvas.winfo_width() > 0:
            x = self.canvas.winfo_width() // 2
        if self.canvas.winfo_height() > 0:
            y = self.canvas.winfo_height() // 2

        gate = Gate(gate_type, x, y)
        self.gates.append(gate)
        self.draw_gate(gate)
        self.update_status(f"✨ Добавлен: {gate_type.value}")

    def draw_gate(self, gate):
        # Очистка старых элементов
        for item in gate.canvas_items + gate.connector_items + gate.glow_items:
            self.canvas.delete(item)
        gate.canvas_items.clear()
        gate.connector_items.clear()
        gate.glow_items.clear()

        x0, y0, x1, y1 = gate.bbox()
        gate_color = COLORS.get(gate.type.value, '#FFFFFF')

        # НЕОНОВЫЙ ЭФФЕКТ: Внешнее свечение (3 слоя)
        if gate.out_val == 1 or gate.selected:  # Свечение для активных/выбранных элементов
            glow_color = gate_color

            # Внешний слой свечения (самый большой и прозрачный)
            glow1 = self.canvas.create_oval(
                x0 - GLOW_SIZE, y0 - GLOW_SIZE,
                x1 + GLOW_SIZE, y1 + GLOW_SIZE,
                fill=glow_color, outline='', stipple='gray50'
            )

            # Средний слой
            glow2 = self.canvas.create_oval(
                x0 - GLOW_SIZE // 2, y0 - GLOW_SIZE // 2,
                x1 + GLOW_SIZE // 2, y1 + GLOW_SIZE // 2,
                fill=glow_color, outline='', stipple='gray75'
            )

            # Внутренний слой
            glow3 = self.canvas.create_oval(
                x0 - GLOW_SIZE // 4, y0 - GLOW_SIZE // 4,
                x1 + GLOW_SIZE // 4, y1 + GLOW_SIZE // 4,
                fill=glow_color, outline=''
            )

            gate.glow_items.extend([glow1, glow2, glow3])

        # Основной прямоугольник с неоновой обводкой
        outline_color = '#FFFFFF' if gate.selected else gate_color
        outline_width = 3 if gate.selected else 2

        # Тёмный фон элемента
        rect_bg = self.canvas.create_rectangle(x0, y0, x1, y1,
                                               fill='#111111', outline='')
        gate.canvas_items.append(rect_bg)

        # Неоновая обводка
        rect_outline = self.canvas.create_rectangle(x0, y0, x1, y1,
                                                    fill='', outline=outline_color,
                                                    width=outline_width)
        gate.canvas_items.append(rect_outline)

        # Текст элемента с неоновым свечением
        if gate.type in (GateType.INPUT, GateType.OUTPUT):
            text = f"{gate.type.value}\n{'⚡' if gate.out_val else '○'}"
            text_color = gate_color
        else:
            text = gate.type.value
            text_color = gate_color

        # Тень текста для эффекта свечения
        text_shadow = self.canvas.create_text(gate.x + 1, gate.y + 1, text=text,
                                              font=('Arial', 9, 'bold'),
                                              fill='#000000')

        # Основной текст
        text_item = self.canvas.create_text(gate.x, gate.y, text=text,
                                            font=('Arial', 9, 'bold'),
                                            fill=text_color)

        gate.canvas_items.extend([text_shadow, text_item])

        # НЕОНОВЫЕ КОННЕКТОРЫ
        for px, py in gate.get_input_positions():
            self.create_neon_connector(gate, px, py, 'input')

        px, py = gate.get_output_position()
        self.create_neon_connector(gate, px, py, 'output')

        # Неоновый индикатор значения
        if gate.out_val == 1:
            val_color = gate_color
            # Свечение для активного значения
            val_glow = self.canvas.create_oval(px - 12, py - 12, px + 12, py + 12,
                                               fill=val_color, outline='', stipple='gray50')
            gate.glow_items.append(val_glow)

        val_item = self.canvas.create_oval(px - 8, py - 8, px + 8, py + 8,
                                           fill=val_color if gate.out_val else '#444444',
                                           outline=gate_color if gate.out_val else '#666666',
                                           width=1)
        gate.canvas_items.append(val_item)

        # Сортировка слоёв: свечение внизу, элементы сверху
        for item in gate.glow_items:
            self.canvas.tag_lower(item)

        for item in gate.canvas_items + gate.connector_items:
            self.canvas.tag_raise(item)

    def create_neon_connector(self, gate, x, y, conn_type):
        # Свечение коннектора
        if conn_type == 'output' and gate.out_val == 1:
            glow = self.canvas.create_oval(x - 8, y - 8, x + 8, y + 8,
                                           fill=COLORS.get(gate.type.value),
                                           outline='', stipple='gray50')
            gate.glow_items.append(glow)

        # Основной коннектор
        conn_color = COLORS.get(gate.type.value) if gate.out_val == 1 else '#666666'
        conn = self.canvas.create_oval(x - CONNECTOR_RADIUS, y - CONNECTOR_RADIUS,
                                       x + CONNECTOR_RADIUS, y + CONNECTOR_RADIUS,
                                       fill=conn_color if gate.out_val == 1 else '#333333',
                                       outline='white' if gate.out_val == 1 else '#555555',
                                       width=1)
        gate.connector_items.append(conn)

    def draw_connection(self, conn):
        if conn.line_item:
            self.canvas.delete(conn.line_item)
        if conn.glow_item:
            self.canvas.delete(conn.glow_item)

        src_x, src_y = conn.source.get_output_position()
        dst_x, dst_y = conn.dest.get_input_positions()[conn.dest_input]

        color = COLORS.get(conn.source.type.value) if conn.source.out_val else COLORS['wire_off']
        width = 4 if conn.source.out_val else 2

        # НЕОНОВОЕ СВЕЧЕНИЕ ДЛЯ АКТИВНЫХ СОЕДИНЕНИЙ
        if conn.source.out_val == 1:
            # Внешнее свечение провода
            glow_width = width + 4
            conn.glow_item = self.canvas.create_line(
                src_x, src_y, dst_x, dst_y,
                fill=color + '66',  # Полупрозрачный цвет
                width=glow_width, smooth=False,
                capstyle=tk.ROUND, joinstyle=tk.ROUND)

            self.canvas.tag_lower(conn.glow_item)

        # Плавная кривая для соединений
        mid_x = (src_x + dst_x) // 2
        conn.line_item = self.canvas.create_line(
            src_x, src_y, mid_x, src_y, mid_x, dst_y, dst_x, dst_y,
            fill=color, width=width, smooth=False,
            arrow='last', arrowshape=(8, 12, 4),
            capstyle=tk.ROUND, joinstyle=tk.ROUND)

        self.canvas.tag_raise(conn.line_item)

    def on_click(self, event):
        x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)

        # Проверка коннекторов
        for gate in reversed(self.gates):
            connector_info = gate.get_connector_at(x, y)
            if connector_info:
                conn_type, index, pos = connector_info

                if conn_type == 'output':
                    self.start_connection(gate)
                    return
                elif conn_type == 'input':
                    if self.pending_connection:
                        self.finish_connection(gate, index)
                    return

        # Проверка вентилей
        for gate in reversed(self.gates):
            if gate.contains(x, y):
                self.select_gate(gate)
                self.dragging_gate = gate
                self.drag_offset = (x - gate.x, y - gate.y)
                return

        # Клик по пустому месту
        self.deselect_all()
        if self.pending_connection:
            self.cancel_connection()

    def on_drag(self, event):
        if self.dragging_gate:
            x = self.canvas.canvasx(event.x)
            y = self.canvas.canvasy(event.y)

            grid_x = round((x - self.drag_offset[0]) / GRID) * GRID
            grid_y = round((y - self.drag_offset[1]) / GRID) * GRID

            self.dragging_gate.x, self.dragging_gate.y = grid_x, grid_y
            self.draw_gate(self.dragging_gate)
            self.update_all_connections()

        elif self.pending_connection and self.temp_line:
            x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
            src_x, src_y = self.pending_connection.get_output_position()
            self.canvas.coords(self.temp_line, src_x, src_y, x, y)

    def on_release(self, event):
        self.dragging_gate = None

    def on_double_click(self, event):
        x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        for gate in self.gates:
            if gate.contains(x, y) and gate.type == GateType.INPUT:
                gate.toggle()
                self.draw_gate(gate)
                self.simulate()
                self.update_status(f"⚡ Переключен вход: {gate.name}")
                break

    def on_right_click(self, event):
        x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)

        for gate in self.gates:
            if gate.contains(x, y):
                self.select_gate(gate)
                self.delete_gate(gate)
                return

        for conn in self.connections:
            src_x, src_y = conn.source.get_output_position()
            dst_x, dst_y = conn.dest.get_input_positions()[conn.dest_input]

            if self.point_line_distance(x, y, src_x, src_y, dst_x, dst_y) < 8:
                self.delete_connection(conn)
                return

    def point_line_distance(self, px, py, x1, y1, x2, y2):
        line_len = math.hypot(x2 - x1, y2 - y1)
        if line_len == 0:
            return math.hypot(px - x1, py - y1)

        t = ((px - x1) * (x2 - x1) + (py - y1) * (y2 - y1)) / (line_len * line_len)
        t = max(0, min(1, t))

        proj_x = x1 + t * (x2 - x1)
        proj_y = y1 + t * (y2 - y1)

        return math.hypot(px - proj_x, py - proj_y)

    def start_connection(self, gate):
        self.pending_connection = gate
        src_x, src_y = gate.get_output_position()

        self.temp_line = self.canvas.create_line(
            src_x, src_y, src_x, src_y,
            dash=(3, 2), width=2,
            fill=COLORS['INPUT'],
            arrow='last', arrowshape=(8, 12, 4))

    def finish_connection(self, gate, input_idx):
        if self.pending_connection and self.pending_connection != gate:
            for conn in self.connections:
                if conn.dest == gate and conn.dest_input == input_idx:
                    self.cancel_connection()
                    self.update_status("💥 Ошибка: вход уже подключен")
                    return

            new_conn = Connection(self.pending_connection, gate, input_idx)
            self.connections.append(new_conn)
            self.draw_connection(new_conn)
            self.simulate()
            self.update_status(f"✨ Соединение создано")

        self.cancel_connection()

    def cancel_connection(self):
        if self.temp_line:
            self.canvas.delete(self.temp_line)
            self.temp_line = None
        self.pending_connection = None

    def select_gate(self, gate):
        self.deselect_all()
        gate.selected = True
        self.selected_gate = gate
        self.draw_gate(gate)
        self.update_status(f"🌀 Выбран: {gate.name}")

    def deselect_all(self):
        for gate in self.gates:
            gate.selected = False
            self.draw_gate(gate)
        self.selected_gate = None

    def simulate(self):
        if not self.gates:
            self.update_status("💥 Нет элементов для симуляции")
            return

        for gate in self.gates:
            if gate.type != GateType.INPUT:
                gate.in_vals = [0] * gate.inputs

        changed = True
        passes = 0
        while changed and passes < 100:
            passes += 1
            changed = False

            for conn in self.connections:
                conn.dest.in_vals[conn.dest_input] = conn.source.out_val

            for gate in self.gates:
                if gate.type != GateType.INPUT:
                    old_val = gate.out_val
                    gate.evaluate()
                    if gate.out_val != old_val:
                        changed = True

        for gate in self.gates:
            self.draw_gate(gate)

        self.update_all_connections()
        self.update_status(f"⚡ Симуляция завершена ({passes} итераций)")

    def update_all_connections(self):
        for conn in self.connections:
            self.draw_connection(conn)

    def show_truth_table(self):
        inputs = [g for g in self.gates if g.type == GateType.INPUT]
        outputs = [g for g in self.gates if g.type == GateType.OUTPUT]

        if not inputs or not outputs:
            messagebox.showinfo("Информация",
                                "Добавьте входы (IN) и выходы (OUT) для таблицы истинности!")
            return

        win = tk.Toplevel(self.root)
        win.title("Таблица истинности")
        win.geometry("500x400")
        win.configure(bg='#0A0A0A')

        # Неоновый заголовок
        tk.Label(win, text="ТАБЛИЦА ИСТИННОСТИ",
                 font=('Arial', 12, 'bold'), bg='#0A0A0A',
                 fg='#00FF9D').pack(pady=10)

        # Создание таблицы в неоновом стиле
        cols = [f"Вход {i + 1}" for i in range(len(inputs))] + [f"Выход {j + 1}" for j in range(len(outputs))]

        # Стиль для Treeview
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("Treeview",
                        background="#1A1A1A",
                        foreground="#00FF9D",
                        fieldbackground="#1A1A1A",
                        font=('Arial', 9))
        style.configure("Treeview.Heading",
                        background="#222222",
                        foreground="#00D0FF",
                        font=('Arial', 9, 'bold'))

        tree = ttk.Treeview(win, columns=cols, show="headings", height=12)

        for col in cols:
            tree.heading(col, text=col, anchor='center')
            tree.column(col, width=60, anchor='center')

        # Сохраняем текущие значения INPUT и соединения
        saved_inputs = [g.out_val for g in inputs]
        saved_connections = [(conn.source, conn.dest, conn.dest_input) for conn in self.connections]

        # Временная функция для симуляции без обновления UI
        def simulate_for_truth_table(input_gates, all_gates, connections):
            # Сброс всех входов (кроме INPUT)
            for gate in all_gates:
                if gate.type != GateType.INPUT:
                    gate.in_vals = [0] * gate.inputs

            # Передаем значения по соединениям
            for conn in connections:
                conn.dest.in_vals[conn.dest_input] = conn.source.out_val

            # Итеративное вычисление
            changed = True
            passes = 0
            while changed and passes < 100:
                passes += 1
                changed = False

                # Передаем значения по соединениям
                for conn in connections:
                    conn.dest.in_vals[conn.dest_input] = conn.source.out_val

                # Вычисляем выходы
                for gate in all_gates:
                    if gate.type != GateType.INPUT:
                        old_val = gate.out_val
                        gate.evaluate()
                        if gate.out_val != old_val:
                            changed = True

            # Возвращаем значения OUTPUT
            return [g.out_val for g in all_gates if g.type == GateType.OUTPUT]

        # Генерируем все комбинации
        for combo in product([0, 1], repeat=len(inputs)):
            # Устанавливаем значения INPUT
            for g, val in zip(inputs, combo):
                g.out_val = val

            # Запускаем симуляцию (без обновления UI)
            out_vals = simulate_for_truth_table(inputs, self.gates, self.connections)

            # Форматируем значения для отображения
            combo_display = list(combo)
            out_vals_display = out_vals

            # Добавляем строку в таблицу
            tree.insert("", tk.END, values=combo_display + out_vals_display)

        # Восстанавливаем исходные значения
        for g, val in zip(inputs, saved_inputs):
            g.out_val = val

        # Восстанавливаем соединения (они могли измениться при симуляции)
        self.connections.clear()
        for source, dest, dest_input in saved_connections:
            self.connections.append(Connection(source, dest, dest_input))

        # Запускаем финальную симуляцию для отображения
        self.simulate()

        scroll = ttk.Scrollbar(win, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)

        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        scroll.pack(side=tk.RIGHT, fill=tk.Y, pady=10)

        # Неоновая кнопка закрытия
        tk.Button(win, text="⚡ ЗАКРЫТЬ ⚡", bg='#222222', fg='#FF0080',
                  font=('Arial', 9, 'bold'), command=win.destroy,
                  highlightbackground='#FF0080',
                  highlightthickness=1).pack(pady=10)

    def delete_selected(self):
        if self.selected_gate:
            self.delete_gate(self.selected_gate)

    def delete_gate(self, gate):
        conns_to_remove = []
        for conn in self.connections:
            if conn.source == gate or conn.dest == gate:
                conns_to_remove.append(conn)

        for conn in conns_to_remove:
            self.delete_connection(conn)

        self.gates.remove(gate)
        for item in gate.canvas_items + gate.connector_items + gate.glow_items:
            self.canvas.delete(item)

        if self.selected_gate == gate:
            self.deselect_all()

        self.simulate()
        self.update_status(f"💥 Удален: {gate.name}")

    def delete_connection(self, conn):
        if conn.line_item:
            self.canvas.delete(conn.line_item)
        if conn.glow_item:
            self.canvas.delete(conn.glow_item)

        if conn in self.connections:
            self.connections.remove(conn)

        self.simulate()
        self.update_status("💥 Соединение удалено")

    def clear_all(self):
        if not self.gates and not self.connections:
            return

        if messagebox.askyesno("Подтверждение", "💥 Очистить всю схему?"):
            for gate in self.gates:
                for item in gate.canvas_items + gate.connector_items + gate.glow_items:
                    self.canvas.delete(item)

            for conn in self.connections:
                if conn.line_item:
                    self.canvas.delete(conn.line_item)
                if conn.glow_item:
                    self.canvas.delete(conn.glow_item)

            self.gates.clear()
            self.connections.clear()
            self.deselect_all()
            self.update_status("💥 Схема очищена")

    def update_status(self, message):
        self.status.config(text=f"🌀 {message}")


def main():
    root = tk.Tk()
    app = CircuitDesigner(root)
    root.mainloop()


if __name__ == "__main__":
    main()