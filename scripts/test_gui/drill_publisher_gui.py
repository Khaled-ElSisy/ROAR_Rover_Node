# import tkinter as tk
# import rclpy
# from rclpy.node import Node
# from std_msgs.msg import Int32MultiArray


# # ============================================================
# # ROS 2 Node
# # ============================================================

# class MotorCommandPublisher(Node):
#     def __init__(self):
#         super().__init__('motor_command_gui')

#         self.publisher = self.create_publisher(
#             Int32MultiArray,
#             '/drilling/motors_cmd',
#             10
#         )

#         # 200 ms = 5 Hz
#         self.timer = self.create_timer(
#             0.2,
#             self.publish_motor_commands
#         )

#         self.platform_motor = 0
#         self.auger_motor = 0

#     def publish_motor_commands(self):
#         msg = Int32MultiArray()

#         msg.data = [
#             int(self.platform_motor),
#             int(self.auger_motor)
#         ]

#         self.publisher.publish(msg)


# # ============================================================
# # GUI
# # ============================================================

# class MotorControlGUI:
#     def __init__(self, root, ros_node):

#         self.root = root
#         self.ros_node = ros_node

#         # Window
#         self.root.title("Drilling Motor Control")
#         self.root.geometry("880x400")
#         self.root.configure(bg="#1e1e1e")
#         self.root.resizable(False, False)
        
#         # Colors
#         self.bg = "#1e1e1e"
#         self.fg = "#ffffff"
#         self.slider_bg = "#2d2d2d"
#         self.green = "#4caf50"
#         self.stop_red = "#d32f2f"

#         # ====================================================
#         # Title
#         # ====================================================

#         title = tk.Label(
#             self.root,
#             text="Drilling Motor Control",
#             font=("Arial", 20, "bold"),
#             bg=self.bg,
#             fg=self.fg
#         )

#         title.pack(pady=(20, 25))

#         # ====================================================
#         # Platform Motor
#         # ====================================================

#         self.create_motor_control(
#             motor_name="Platform motor:",
#             motor_type="platform"
#         )

#         # ====================================================
#         # Auger Motor
#         # ====================================================

#         self.create_motor_control(
#             motor_name="Auger motor:",
#             motor_type="auger"
#         )

#         # ====================================================
#         # RESET ALL
#         # ====================================================

#         reset_button = tk.Button(
#             self.root,
#             text="RESET ALL",
#             font=("Arial", 15, "bold"),
#             width=15,
#             height=2,
#             bg="#333333",
#             fg=self.fg,
#             activebackground="#555555",
#             activeforeground=self.fg,
#             relief="flat",
#             cursor="hand2",
#             command=self.reset_all
#         )

#         reset_button.pack(pady=(20, 20))

#         # ====================================================
#         # Status
#         # ====================================================

#         status = tk.Label(
#             self.root,
#             text="Publishing: /drilling/motors_cmd  •  5 Hz",
#             font=("Arial", 15),
#             bg=self.bg,
#             fg="#aaaaaa"
#         )

#         status.pack()

#         # Window close
#         self.root.protocol(
#             "WM_DELETE_WINDOW",
#             self.close
#         )

#     # ========================================================
#     # Create motor control
#     # ========================================================

#     def create_motor_control(self, motor_name, motor_type):

#         # Main row
#         frame = tk.Frame(
#             self.root,
#             bg=self.bg
#         )

#         frame.pack(
#             fill="x",
#             padx=30,
#             pady=10
#         )

#         # ----------------------------------------------------
#         # Motor label
#         # ----------------------------------------------------

#         label = tk.Label(
#             frame,
#             text=motor_name,
#             font=("Arial", 15, "bold"),
#             bg=self.bg,
#             fg=self.fg,
#             width=17,
#             anchor="w"
#         )

#         label.grid(
#             row=0,
#             column=0,
#             padx=(0, 10)
#         )

#         # ----------------------------------------------------
#         # Slider
#         # ----------------------------------------------------

#         slider = tk.Scale(
#             frame,
#             from_=-1023,
#             to=1023,
#             orient="horizontal",
#             resolution=1,
#             length=400,
#             showvalue=False,
#             bg=self.slider_bg,
#             fg=self.fg,
#             troughcolor="#555555",
#             highlightthickness=0,
#             activebackground=self.green,
#             bd=0
#         )

#         slider.set(0)

#         # Put slider in its own column
#         slider.grid(
#             row=0,
#             column=1,
#             padx=5
#         )

#         # ----------------------------------------------------
#         # Value display
#         # ----------------------------------------------------

#         value_label = tk.Label(
#             frame,
#             text="0",
#             font=("Arial", 15, "bold"),
#             bg=self.bg,
#             fg=self.green,
#             width=6
#         )

#         value_label.grid(
#             row=0,
#             column=2,
#             padx=5
#         )

#         # ----------------------------------------------------
#         # STOP button
#         # ----------------------------------------------------

#         stop_button = tk.Button(
#             frame,
#             text="STOP",
#             font=("Arial", 15, "bold"),
#             width=8,
#             height=2,
#             bg=self.stop_red,
#             fg=self.fg,
#             activebackground="#f44336",
#             activeforeground=self.fg,
#             relief="flat",
#             cursor="hand2"
#         )

#         stop_button.grid(
#             row=0,
#             column=3,
#             padx=(10, 0)
#         )

#         # ----------------------------------------------------
#         # Connect slider + button to motor
#         # ----------------------------------------------------

#         if motor_type == "platform":

#             slider.configure(
#                 command=self.platform_changed
#             )

#             stop_button.configure(
#                 command=self.stop_platform
#             )

#             self.platform_slider = slider
#             self.platform_value = value_label

#         elif motor_type == "auger":

#             slider.configure(
#                 command=self.auger_changed
#             )

#             stop_button.configure(
#                 command=self.stop_auger
#             )

#             self.auger_slider = slider
#             self.auger_value = value_label

#     # ========================================================
#     # Slider callbacks
#     # ========================================================

#     def platform_changed(self, value):

#         value = int(float(value))

#         self.ros_node.platform_motor = value

#         self.platform_value.config(
#             text=str(value)
#         )

#     def auger_changed(self, value):

#         value = int(float(value))

#         self.ros_node.auger_motor = value

#         self.auger_value.config(
#             text=str(value)
#         )

#     # ========================================================
#     # STOP buttons
#     # ========================================================

#     def stop_platform(self):

#         self.platform_slider.set(0)

#         self.ros_node.platform_motor = 0

#         self.platform_value.config(
#             text="0"
#         )

#     def stop_auger(self):

#         self.auger_slider.set(0)

#         self.ros_node.auger_motor = 0

#         self.auger_value.config(
#             text="0"
#         )

#     # ========================================================
#     # RESET ALL
#     # ========================================================

#     def reset_all(self):

#         self.platform_slider.set(0)
#         self.auger_slider.set(0)

#         self.ros_node.platform_motor = 0
#         self.ros_node.auger_motor = 0

#         self.platform_value.config(
#             text="0"
#         )

#         self.auger_value.config(
#             text="0"
#         )

#     # ========================================================
#     # Close
#     # ========================================================

#     def close(self):

#         self.ros_node.destroy_node()

#         rclpy.shutdown()

#         self.root.destroy()


# # ============================================================
# # Main
# # ============================================================

# def main():

#     rclpy.init()

#     ros_node = MotorCommandPublisher()

#     root = tk.Tk()

#     MotorControlGUI(
#         root,
#         ros_node
#     )

#     # Process ROS 2 callbacks without blocking Tkinter
#     def ros_spin():

#         if rclpy.ok():

#             rclpy.spin_once(
#                 ros_node,
#                 timeout_sec=0
#             )

#             root.after(
#                 10,
#                 ros_spin
#             )

#     ros_spin()

#     root.mainloop()


# if __name__ == "__main__":
#     main()



import tkinter as tk
import rclpy
from rclpy.node import Node
from std_msgs.msg import Int32MultiArray


# ============================================================
# ROS 2 Node
# ============================================================

class MotorCommandPublisher(Node):
    def __init__(self):
        super().__init__('motor_command_gui')

        self.publisher = self.create_publisher(
            Int32MultiArray,
            '/drilling/motors_cmd',
            10
        )

        # 200 ms = 5 Hz
        self.timer = self.create_timer(
            0.2,
            self.publish_motor_commands
        )

        self.platform_motor = 0
        self.auger_motor = 0
        self.servo_angle = 0

    def publish_motor_commands(self):
        msg = Int32MultiArray()

        msg.data = [
            int(self.platform_motor),
            int(self.auger_motor),
            int(self.servo_angle)
        ]

        self.publisher.publish(msg)


# ============================================================
# GUI
# ============================================================

class MotorControlGUI:
    def __init__(self, root, ros_node):

        self.root = root
        self.ros_node = ros_node

        # Window
        self.root.title("Drilling Motor Control")
        self.root.geometry("880x480")
        self.root.configure(bg="#1e1e1e")
        self.root.resizable(False, False)

        # Colors
        self.bg = "#1e1e1e"
        self.fg = "#ffffff"
        self.slider_bg = "#2d2d2d"
        self.green = "#4caf50"
        self.stop_red = "#d32f2f"

        # ====================================================
        # Title
        # ====================================================

        title = tk.Label(
            self.root,
            text="Drilling Motor Control",
            font=("Arial", 20, "bold"),
            bg=self.bg,
            fg=self.fg
        )

        title.pack(pady=(20, 15))

        # ====================================================
        # Platform Motor
        # ====================================================

        self.create_motor_control(
            motor_name="Platform motor:",
            motor_type="platform",
            min_val=-1023,
            max_val=1023,
            default_val=0
        )

        # ====================================================
        # Auger Motor
        # ====================================================

        self.create_motor_control(
            motor_name="Auger motor:",
            motor_type="auger",
            min_val=-1023,
            max_val=1023,
            default_val=0
        )

        # ====================================================
        # Servo Angle
        # ====================================================

        self.create_motor_control(
            motor_name="Servo Angle:",
            motor_type="servo",
            min_val=0,
            max_val=180,
            default_val=0
        )

        # ====================================================
        # RESET ALL
        # ====================================================

        reset_button = tk.Button(
            self.root,
            text="RESET ALL",
            font=("Arial", 15, "bold"),
            width=15,
            height=2,
            bg="#333333",
            fg=self.fg,
            activebackground="#555555",
            activeforeground=self.fg,
            relief="flat",
            cursor="hand2",
            command=self.reset_all
        )

        reset_button.pack(pady=(15, 15))

        # ====================================================
        # Status
        # ====================================================

        status = tk.Label(
            self.root,
            text="Publishing: /drilling/motors_cmd  •  5 Hz",
            font=("Arial", 15),
            bg=self.bg,
            fg="#aaaaaa"
        )

        status.pack()

        # Window close
        self.root.protocol(
            "WM_DELETE_WINDOW",
            self.close
        )

    # ========================================================
    # Create motor control
    # ========================================================

    def create_motor_control(self, motor_name, motor_type, min_val, max_val, default_val):

        # Main row
        frame = tk.Frame(
            self.root,
            bg=self.bg
        )

        frame.pack(
            fill="x",
            padx=30,
            pady=8
        )

        # ----------------------------------------------------
        # Motor label
        # ----------------------------------------------------

        label = tk.Label(
            frame,
            text=motor_name,
            font=("Arial", 15, "bold"),
            bg=self.bg,
            fg=self.fg,
            width=17,
            anchor="w"
        )

        label.grid(
            row=0,
            column=0,
            padx=(0, 10)
        )

        # ----------------------------------------------------
        # Slider
        # ----------------------------------------------------

        slider = tk.Scale(
            frame,
            from_=min_val,
            to=max_val,
            orient="horizontal",
            resolution=1,
            length=400,
            showvalue=False,
            bg=self.slider_bg,
            fg=self.fg,
            troughcolor="#555555",
            highlightthickness=0,
            activebackground=self.green,
            bd=0
        )

        slider.set(default_val)

        # Put slider in its own column
        slider.grid(
            row=0,
            column=1,
            padx=5
        )

        # ----------------------------------------------------
        # Value display
        # ----------------------------------------------------

        value_label = tk.Label(
            frame,
            text=str(default_val),
            font=("Arial", 15, "bold"),
            bg=self.bg,
            fg=self.green,
            width=6
        )

        value_label.grid(
            row=0,
            column=2,
            padx=5
        )

        # ----------------------------------------------------
        # STOP button
        # ----------------------------------------------------

        stop_button = tk.Button(
            frame,
            text="STOP",
            font=("Arial", 15, "bold"),
            width=8,
            height=1,
            bg=self.stop_red,
            fg=self.fg,
            activebackground="#f44336",
            activeforeground=self.fg,
            relief="flat",
            cursor="hand2"
        )

        stop_button.grid(
            row=0,
            column=3,
            padx=(10, 0)
        )

        # ----------------------------------------------------
        # Connect slider + button to motor
        # ----------------------------------------------------

        if motor_type == "platform":

            slider.configure(
                command=self.platform_changed
            )

            stop_button.configure(
                command=self.stop_platform
            )

            self.platform_slider = slider
            self.platform_value = value_label

        elif motor_type == "auger":

            slider.configure(
                command=self.auger_changed
            )

            stop_button.configure(
                command=self.stop_auger
            )

            self.auger_slider = slider
            self.auger_value = value_label

        elif motor_type == "servo":

            slider.configure(
                command=self.servo_changed
            )

            stop_button.configure(
                command=self.stop_servo
            )

            self.servo_slider = slider
            self.servo_value = value_label

    # ========================================================
    # Slider callbacks
    # ========================================================

    def platform_changed(self, value):

        value = int(float(value))

        self.ros_node.platform_motor = value

        self.platform_value.config(
            text=str(value)
        )

    def auger_changed(self, value):

        value = int(float(value))

        self.ros_node.auger_motor = value

        self.auger_value.config(
            text=str(value)
        )

    def servo_changed(self, value):

        value = int(float(value))

        self.ros_node.servo_angle = value

        self.servo_value.config(
            text=str(value)
        )

    # ========================================================
    # STOP buttons
    # ========================================================

    def stop_platform(self):

        self.platform_slider.set(0)

        self.ros_node.platform_motor = 0

        self.platform_value.config(
            text="0"
        )

    def stop_auger(self):

        self.auger_slider.set(0)

        self.ros_node.auger_motor = 0

        self.auger_value.config(
            text="0"
        )

    def stop_servo(self):

        self.servo_slider.set(0)

        self.ros_node.servo_angle = 0

        self.servo_value.config(
            text="0"
        )

    # ========================================================
    # RESET ALL
    # ========================================================

    def reset_all(self):

        self.platform_slider.set(0)
        self.auger_slider.set(0)
        self.servo_slider.set(0)

        self.ros_node.platform_motor = 0
        self.ros_node.auger_motor = 0
        self.ros_node.servo_angle = 0

        self.platform_value.config(
            text="0"
        )

        self.auger_value.config(
            text="0"
        )

        self.servo_value.config(
            text="0"
        )

    # ========================================================
    # Close
    # ========================================================

    def close(self):

        self.ros_node.destroy_node()

        rclpy.shutdown()

        self.root.destroy()


# ============================================================
# Main
# ============================================================

def main():

    rclpy.init()

    ros_node = MotorCommandPublisher()

    root = tk.Tk()

    MotorControlGUI(
        root,
        ros_node
    )

    # Process ROS 2 callbacks without blocking Tkinter
    def ros_spin():

        if rclpy.ok():

            rclpy.spin_once(
                ros_node,
                timeout_sec=0
            )

            root.after(
                10,
                ros_spin
            )

    ros_spin()

    root.mainloop()


if __name__ == "__main__":
    main()