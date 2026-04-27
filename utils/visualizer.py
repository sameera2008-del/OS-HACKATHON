import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import collections

class LiveChart:
    """
    Helper for drawing live performance charts in the CustomTkinter GUI.
    """
    def __init__(self, master, title="Performance", max_data=20):
        self.master = master
        self.max_data = max_data
        self.data = collections.deque([0]*max_data, maxlen=max_data)
        
        # Setup Figure
        self.fig, self.ax = plt.subplots(figsize=(4, 2), dpi=100)
        self.line, = self.ax.plot(self.data, color='cyan')
        
        # Style
        self.fig.patch.set_facecolor('#2b2b2b')
        self.ax.set_facecolor('#2b2b2b')
        self.ax.tick_params(colors='white')
        self.ax.spines['bottom'].set_color('white')
        self.ax.spines['top'].set_color('white')
        self.ax.spines['left'].set_color('white')
        self.ax.spines['right'].set_color('white')
        self.ax.set_title(title, color='white', fontsize=10)
        self.ax.set_ylim(0, 10)  # Dynamic scaling handled later
        
        # Create Canvas
        self.canvas = FigureCanvasTkAgg(self.fig, master=master)
        self.widget = self.canvas.get_tk_widget()

    def update_data(self, new_val):
        """Update chart with a new throughput value."""
        self.data.append(new_val)
        self.line.set_ydata(self.data)
        
        # Adjust Y-Axis
        max_v = max(self.data)
        if max_v > 0:
            self.ax.set_ylim(0, max_v * 1.5)
        
        self.canvas.draw()
