import tkinter as tk
from tkinter import colorchooser

MIN_SIZE = 10


def clamp(value, low, high):
    return max(low, min(value, high))


# ---------- Фигуры ----------

class Shape:
    """Базовый класс: вся геометрия, выделение и контроль границ."""
    equal_sides = False  # True у круга и квадрата

    def __init__(self, x, y):
        self.w, self.h = 80, 80 if self.equal_sides else 60
        self.x, self.y = x - self.w // 2, y - self.h // 2  # (x, y) - центр фигуры
        self.color = "black"
        self.selected = False

    def fit(self, max_w, max_h):
        """Единственное место, где фигура возвращается в рабочую область."""
        self.w = clamp(self.w, MIN_SIZE, max_w - 1)
        self.h = clamp(self.h, MIN_SIZE, max_h - 1)
        if self.equal_sides:
            self.w = self.h = min(self.w, self.h)
        self.x = clamp(self.x, 1, max_w - self.w)
        self.y = clamp(self.y, 1, max_h - self.h)

    def limit_shift(self, dx, dy, max_w, max_h):
        """Насколько из сдвига (dx, dy) фигура может пройти до края."""
        return (clamp(dx, 1 - self.x, max_w - self.w - self.x),
                clamp(dy, 1 - self.y, max_h - self.h - self.y))

    def move(self, dx, dy, max_w, max_h):
        """Сдвиг на (dx, dy) в пределах рабочей области."""
        self.x += dx
        self.y += dy
        self.fit(max_w, max_h)

    def resize(self, dw, dh, max_w, max_h):
        """Изменение ширины на dw и высоты на dh."""
        if self.equal_sides:
            dw = dh = dw or dh
        # растём только до края, фигуру при этом не сдвигаем
        self.w = min(self.w + dw, max_w - self.x)
        self.h = min(self.h + dh, max_h - self.y)
        self.fit(max_w, max_h)

    def contains(self, px, py):
        """Попала ли точка в прямоугольник, описанный вокруг фигуры."""
        return self.x <= px <= self.x + self.w and self.y <= py <= self.y + self.h

    def draw(self, canvas):
        """Фигура и, если выбрана, рамка выделения."""
        box = (self.x, self.y, self.x + self.w, self.y + self.h)
        self.draw_shape(canvas, box)
        if self.selected:
            canvas.create_rectangle(box, outline="red", dash=(4, 4), width=2)

    def draw_shape(self, canvas, box):
        raise NotImplementedError


class Rectangle(Shape):
    def draw_shape(self, canvas, box):
        canvas.create_rectangle(box, outline=self.color, width=2)


class Square(Rectangle):
    equal_sides = True


class Ellipse(Shape):
    def draw_shape(self, canvas, box):
        canvas.create_oval(box, outline=self.color, width=2)


class Circle(Ellipse):
    equal_sides = True


class Triangle(Shape):
    def draw_shape(self, canvas, box):
        left, top, right, bottom = box
        canvas.create_polygon((left + right) // 2, top, left, bottom, right, bottom,
                              outline=self.color, fill="", width=2)


class Line(Shape):
    def draw_shape(self, canvas, box):
        canvas.create_line(box, fill=self.color, width=2)


# ---------- Контейнер (из Л.Р.3, без изменений) ----------

class MyStorage:
    """Только хранит объекты и даёт по ним пройти. О фигурах ничего не знает."""

    def __init__(self):
        self.__items = []    # приватное хранилище
        self.__current = 0   # позиция обхода

    def add(self, item):
        self.__items.append(item)

    def first(self):
        self.__current = 0

    def next(self):
        self.__current += 1

    def eol(self):
        return self.__current >= len(self.__items)

    def get_object(self):
        return self.__items[self.__current]

    def remove_current(self):
        # после удаления текущей позицией становится следующий объект
        del self.__items[self.__current]

    def get_count(self):
        return len(self.__items)


# ---------- Логика редактора (ничего не знает об окне и событиях) ----------

class Scene:
    def __init__(self):
        self.storage = MyStorage()

    def items(self):
        """Все фигуры списком, в порядке создания."""
        result = []
        self.storage.first()
        while not self.storage.eol():
            result.append(self.storage.get_object())
            self.storage.next()
        return result

    def selected(self):
        return [s for s in self.items() if s.selected]

    def click(self, x, y, ctrl, shape_class, bounds):
        """Правила выбора и создания фигур по щелчку."""
        hits = [s for s in self.items() if s.contains(x, y)]
        if hits and ctrl:
            # выделяем все сразу; если все уже выделены, снимаем выделение
            value = not all(s.selected for s in hits)
            for shape in hits:
                shape.selected = value
        elif hits:
            # по очереди: следующая после выделенной, по кругу
            marked = [i for i, s in enumerate(hits) if s.selected]
            index = (marked[0] + 1) % len(hits) if len(marked) == 1 else len(hits) - 1
            self.select_all(False)
            hits[index].selected = True
        elif not ctrl:  # щелчок по пустому месту без Ctrl
            if self.selected():
                self.select_all(False)
            else:
                shape = shape_class(x, y)
                shape.fit(*bounds)
                self.storage.add(shape)

    def select_all(self, value):
        for shape in self.items():
            shape.selected = value

    def move_selected(self, dx, dy, bounds):
        selected = self.selected()
        for shape in selected:  # группу тормозит самая близкая к краю фигура
            dx, dy = shape.limit_shift(dx, dy, *bounds)
        for shape in selected:
            shape.move(dx, dy, *bounds)

    def resize_selected(self, dw, dh, bounds):
        for shape in self.selected():
            shape.resize(dw, dh, *bounds)

    def paint_selected(self, color):
        for shape in self.selected():
            shape.color = color

    def remove_selected(self):
        self.storage.first()
        while not self.storage.eol():
            if self.storage.get_object().selected:
                self.storage.remove_current()
            else:
                self.storage.next()

    def fit_all(self, bounds):
        for shape in self.items():
            shape.fit(*bounds)

    def draw(self, canvas):
        for shape in self.items():
            shape.draw(canvas)


# ---------- Интерфейс ----------

SHAPES = [("Прямоугольник", Rectangle), ("Квадрат", Square), ("Эллипс", Ellipse),
          ("Круг", Circle), ("Треугольник", Triangle), ("Отрезок", Line)]

ARROWS = {"Left": (-1, 0), "Right": (1, 0), "Up": (0, -1), "Down": (0, 1)}

SHIFT, CTRL = 0x1, 0x4     # биты event.state
KEY_A, KEY_C = 65, 67      # коды клавиш Windows, работают в любой раскладке


class Editor:
    """Окно: переводит действия пользователя в вызовы Scene и перерисовывает."""

    def __init__(self, root):
        self.scene = Scene()
        self.tool = tk.IntVar(value=0)  # номер выбранной фигуры в SHAPES

        menu = tk.Menu(root)
        figures = tk.Menu(menu, tearoff=0)
        edit = tk.Menu(menu, tearoff=0)
        menu.add_cascade(label="Фигуры", menu=figures)
        menu.add_cascade(label="Правка", menu=edit)
        root.config(menu=menu)

        toolbar = tk.Frame(root)
        toolbar.pack(fill=tk.X)
        for i, (title, _) in enumerate(SHAPES):
            figures.add_radiobutton(label=title, variable=self.tool, value=i)
            tk.Radiobutton(toolbar, text=title, variable=self.tool, value=i,
                           indicatoron=False, padx=5).pack(side=tk.LEFT)

        for title, key, action in [
            ("Цвет...", "C", self.pick_color),
            ("Удалить", "Del", self.delete_selected),
            ("Выделить всё", "Ctrl+A", lambda: self.select_all(True)),
            ("Снять выделение", "Esc", lambda: self.select_all(False)),
        ]:
            edit.add_command(label=title, accelerator=key, command=action)
            tk.Button(toolbar, text=title, command=action).pack(side=tk.RIGHT)

        tk.Label(root, text="Клик: создать или выбрать | Ctrl+клик: несколько | "
                 "Стрелки: двигать (Ctrl: по 1 px) | Shift+стрелки: размер").pack(side=tk.BOTTOM)
        self.canvas = tk.Canvas(root, bg="white", highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)

        self.canvas.bind("<Button-1>", self.on_click)
        self.canvas.bind("<Configure>", self.on_resize)
        root.bind("<Key>", self.on_key)

    def bounds(self):
        """Правый и нижний край рабочей области."""
        return self.canvas.winfo_width() - 1, self.canvas.winfo_height() - 1

    def redraw(self):
        self.canvas.delete("all")
        self.scene.draw(self.canvas)

    def on_resize(self, event):
        self.scene.fit_all(self.bounds())
        self.redraw()

    def on_click(self, event):
        shape_class = SHAPES[self.tool.get()][1]
        self.scene.click(event.x, event.y, bool(event.state & CTRL),
                         shape_class, self.bounds())
        self.redraw()

    def on_key(self, event):
        ctrl = event.state & CTRL
        if event.keysym in ARROWS:
            step = 1 if ctrl else 10
            dx, dy = (step * d for d in ARROWS[event.keysym])
            if event.state & SHIFT:
                self.scene.resize_selected(dx, dy, self.bounds())
            else:
                self.scene.move_selected(dx, dy, self.bounds())
            self.redraw()
        elif event.keysym == "Delete":
            self.delete_selected()
        elif event.keysym == "Escape":
            self.select_all(False)
        elif ctrl and event.keycode == KEY_A:
            self.select_all(True)
        elif not ctrl and event.keycode == KEY_C:
            self.pick_color()

    def delete_selected(self):
        self.scene.remove_selected()
        self.redraw()

    def select_all(self, value):
        self.scene.select_all(value)
        self.redraw()

    def pick_color(self):
        if not self.scene.selected():
            return
        color = colorchooser.askcolor()[1]  # None, если нажали «Отмена»
        if color:
            self.scene.paint_selected(color)
            self.redraw()


if __name__ == "__main__":
    root = tk.Tk()
    root.title("Визуальный редактор (Л.Р.4)")
    root.geometry("900x600")
    root.minsize(750, 300)
    Editor(root)
    root.mainloop()
