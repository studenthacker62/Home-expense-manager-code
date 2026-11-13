
from anvil import *
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables
import anvil.server
from ._anvil_designer import StatictisTemplate
from plotly import graph_objects as go

class Statictis(StatictisTemplate):

    def __init__(self, **properties):
        self.init_components(**properties)

        self.create_pie_chart()

    def create_pie_chart(self):

        self.plot_1.data = [
            go.Pie(
                labels=[
                    "BS Islamic Studies",
                    "MPhil Islamic Studies",
                    "PhD Islamic Studies",
                    "BS Bridging"
                ],
                values=[40, 25, 15, 20],
                hole=0.35,
                textinfo="label+percent",
                hoverinfo="label+value+percent"
            )
        ]

        self.plot_1.layout.title = "Student Enrollment Distribution"
        self.plot_1.layout.height = 400
        self.plot_1.layout.showlegend = True

    @handle("outlined_button_1", "click")
    def outlined_button_1_click(self, **event_args):
      """This method is called when the button is clicked"""
      open_form('Dashboard')
