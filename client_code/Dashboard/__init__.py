
from ._anvil_designer import DashboardTemplate
from anvil import *
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables
import anvil.server
import plotly.graph_objects as go


class Dashboard(DashboardTemplate):

    def __init__(self, **properties):
        super().__init__(**properties)

        # Create Line Graph
        self.create_line_graph()

    def create_line_graph(self):

        self.plot_1.data = [
            go.Scatter(
                x=["January", "February", "March",
                   "April", "May", "June"],
                y=[120, 150, 180, 160, 220, 250],
                mode="lines+markers",
                name="Monthly Expenses",
                line=dict(width=3),
                marker=dict(size=8)
            )
        ]

        self.plot_1.layout.title = "Monthly Expense Trends"
        self.plot_1.layout.xaxis.title = "Month"
        self.plot_1.layout.yaxis.title = "Expenses (PKR)"
        self.plot_1.layout.height = 350
        self.plot_1.layout.showlegend = False

    @handle("outlined_button_1", "click")
    def outlined_button_1_click(self, **event_args):
        open_form("Add_expenses")

    @handle("outlined_button_2", "click")
    def outlined_button_2_click(self, **event_args):
        open_form("Daily_expenses")

    @handle("outlined_button_3", "click")
    def outlined_button_3_click(self, **event_args):
        open_form("Monthly_expenses")

    @handle("outlined_button_4", "click")
    def outlined_button_4_click(self, **event_args):
        open_form("Statictis")
