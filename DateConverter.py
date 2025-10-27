import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, timedelta
import pytz
import json
import os.path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# Calendar API scope only
SCOPES = [
    'https://www.googleapis.com/auth/calendar.events'
]

class AuthorizationDialog:
    """Dialog window shown during Google authorization"""
    def __init__(self, parent):
        self.cancelled = False
        self.auth_url = None
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Google Authorization")
        self.dialog.geometry("450x280")
        self.dialog.resizable(False, False)
        
        # Center the dialog
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Main frame
        frame = ttk.Frame(self.dialog, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)
        
        # Icon and message
        message = ttk.Label(frame, 
                          text="🔐 Google Authorization Required",
                          font=('Arial', 14, 'bold'))
        message.pack(pady=(0, 10))
        
        info = ttk.Label(frame, 
                        text="A browser window should open automatically.\n\n"
                             "Please complete the authorization process:\n"
                             "1. Sign in to your Google account\n"
                             "2. Click 'Advanced' if you see a warning\n"
                             "3. Click 'Go to Date Converter (unsafe)'\n"
                             "4. Allow the requested permissions\n\n"
                             "If the browser didn't open, click the button below.",
                        justify=tk.LEFT)
        info.pack(pady=10)
        
        # Open browser button (initially hidden)
        self.open_browser_btn = ttk.Button(frame, text="Open Browser Manually", 
                                          command=self.open_browser_manually)
        self.open_browser_btn.pack(pady=5)
        
        # Cancel button
        cancel_btn = ttk.Button(frame, text="Cancel", command=self.cancel)
        cancel_btn.pack(pady=5)
        
        # Handle window close button
        self.dialog.protocol("WM_DELETE_WINDOW", self.cancel)
    
    def set_auth_url(self, url):
        """Store the authorization URL for manual opening"""
        self.auth_url = url
    
    def open_browser_manually(self):
        """Open the browser manually if auto-open failed"""
        if self.auth_url:
            import webbrowser
            webbrowser.open(self.auth_url)
    
    def cancel(self):
        """Handle cancellation"""
        self.cancelled = True
        self.dialog.destroy()
    
    def close(self):
        """Close the dialog after successful authorization"""
        if not self.cancelled:  
            try:
                self.dialog.destroy()
            except:
                pass

class DateTimeConverter:
    def __init__(self, root):
        """Initialize the GUI window and all components"""
        self.root = root
        self.root.title("Date Converter")
        self.root.geometry("500x750")
        self.root.resizable(False, False)
        
        # Variable to store the converted datetime for notification scheduling
        self.converted_datetime = None
        self.source_datetime = None
        
        # Create main frame with padding
        main_frame = ttk.Frame(root, padding="20")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Title label
        title_label = ttk.Label(main_frame, text="Convert given date to Turkey timezone", 
                                font=('Arial', 16, 'bold'))
        title_label.grid(row=0, column=0, columnspan=2, pady=(0, 20))
        
        # Year input
        ttk.Label(main_frame, text="Year:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.year_entry = ttk.Entry(main_frame, width=30)
        self.year_entry.grid(row=1, column=1, pady=5)
        self.year_entry.insert(0, str(datetime.now().year))
        
        # Month input
        ttk.Label(main_frame, text="Month (1-12):").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.month_entry = ttk.Entry(main_frame, width=30)
        self.month_entry.grid(row=2, column=1, pady=5)
        self.month_entry.insert(0, str(datetime.now().month))
        
        # Day input
        ttk.Label(main_frame, text="Day (1-31):").grid(row=3, column=0, sticky=tk.W, pady=5)
        self.day_entry = ttk.Entry(main_frame, width=30)
        self.day_entry.grid(row=3, column=1, pady=5)
        self.day_entry.insert(0, str(datetime.now().day))
        
        # Hour input
        ttk.Label(main_frame, text="Hour:").grid(row=4, column=0, sticky=tk.W, pady=5)
        self.hour_entry = ttk.Entry(main_frame, width=30)
        self.hour_entry.grid(row=4, column=1, pady=5)
        self.hour_entry.insert(0, "12")
        
        # Minute input
        ttk.Label(main_frame, text="Minute (0-59):").grid(row=5, column=0, sticky=tk.W, pady=5)
        self.minute_entry = ttk.Entry(main_frame, width=30)
        self.minute_entry.grid(row=5, column=1, pady=5)
        self.minute_entry.insert(0, "0")
        
        # Time format selection (AM/PM or 24-hour)
        ttk.Label(main_frame, text="Time Format:").grid(row=6, column=0, sticky=tk.W, pady=5)
        self.format_var = tk.StringVar(value="24-hour")
        format_frame = ttk.Frame(main_frame)
        format_frame.grid(row=6, column=1, sticky=tk.W, pady=5)
        
        ttk.Radiobutton(format_frame, text="24-hour", variable=self.format_var, 
                        value="24-hour").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(format_frame, text="AM", variable=self.format_var, 
                        value="AM").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(format_frame, text="PM", variable=self.format_var, 
                        value="PM").pack(side=tk.LEFT, padx=5)
        
        # Source timezone selection dropdown
        ttk.Label(main_frame, text="Source Timezone:").grid(row=7, column=0, sticky=tk.W, pady=5)
        
        # Common timezone abbreviations mapped to their pytz timezone names
        self.timezone_map = {
            "UTC (Coordinated Universal Time)": "UTC",
            "GMT (Greenwich Mean Time)": "GMT",
            "EST (Eastern Standard Time)": "US/Eastern",
            "EDT (Eastern Daylight Time)": "US/Eastern",
            "CST (Central Standard Time)": "US/Central",
            "CDT (Central Daylight Time)": "US/Central",
            "MST (Mountain Standard Time)": "US/Mountain",
            "MDT (Mountain Daylight Time)": "US/Mountain",
            "PST (Pacific Standard Time)": "US/Pacific",
            "PDT (Pacific Daylight Time)": "US/Pacific",
            "CEST (Central European Summer Time)": "Europe/Paris",
            "CET (Central European Time)": "Europe/Paris",
            "BST (British Summer Time)": "Europe/London",
            "IST (Indian Standard Time)": "Asia/Kolkata",
            "JST (Japan Standard Time)": "Asia/Tokyo",
            "AEST (Australian Eastern Standard Time)": "Australia/Sydney",
            "NZST (New Zealand Standard Time)": "Pacific/Auckland",
            "TRT (Turkey Time / GMT+3)": "Europe/Istanbul",
        }
        
        self.timezone_var = tk.StringVar(value="UTC (Coordinated Universal Time)")
        self.timezone_dropdown = ttk.Combobox(main_frame, textvariable=self.timezone_var, 
                                              values=list(self.timezone_map.keys()),
                                              state="readonly", width=27)
        self.timezone_dropdown.grid(row=7, column=1, pady=5)
        
        # Convert button
        convert_btn = ttk.Button(main_frame, text="Convert to Turkey Timezone", 
                                 command=self.convert_time)
        convert_btn.grid(row=8, column=0, columnspan=2, pady=20)
        
        # Result display area (removed cursor to eliminate blinking |)
        self.result_text = tk.Text(main_frame, height=8, width=50, 
                                   font=('Arial', 10), cursor="arrow")
        self.result_text.grid(row=9, column=0, columnspan=2, pady=10)
        
        # Notification options frame (initially hidden)
        self.notification_frame = ttk.LabelFrame(main_frame, text="Calendar Reminder Options", 
                                                  padding="15")
        self.notification_frame.grid(row=10, column=0, columnspan=2, pady=10, sticky=(tk.W, tk.E, tk.N, tk.S))
        self.notification_frame.grid_remove()  # Hide initially
        
        # Notification checkbox
        self.notify_var = tk.BooleanVar(value=False)
        self.notify_check = ttk.Checkbutton(self.notification_frame, 
                                           text="Create Google Calendar reminder",
                                           variable=self.notify_var,
                                           command=self.toggle_notification_options)
        self.notify_check.grid(row=0, column=0, columnspan=2, pady=5, sticky=tk.W)
        
        # Event title input
        ttk.Label(self.notification_frame, text="Event Title:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.event_title_entry = ttk.Entry(self.notification_frame, width=30)
        self.event_title_entry.grid(row=1, column=1, pady=5, sticky=tk.W)
        self.event_title_entry.insert(0, "Important Date")
        
        # Days before notification
        ttk.Label(self.notification_frame, text="Remind me:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.days_before_var = tk.StringVar(value="On the day")
        days_options = ["On the day", "1 day before", "2 days before", "3 days before", 
                       "4 days before", "5 days before", "6 days before", "7 days before"]
        self.days_dropdown = ttk.Combobox(self.notification_frame, textvariable=self.days_before_var,
                                         values=days_options, state="readonly", width=27)
        self.days_dropdown.grid(row=2, column=1, pady=5, sticky=tk.W)
        self.days_dropdown.bind("<<ComboboxSelected>>", self.toggle_hours_dropdown)
        
        # Hours before (only shown when "On the day" is selected)
        self.hours_label = ttk.Label(self.notification_frame, text="Hours before:")
        self.hours_before_var = tk.StringVar(value="1")
        hours_options = [str(i) for i in range(1, 25)]
        self.hours_dropdown = ttk.Combobox(self.notification_frame, textvariable=self.hours_before_var,
                                          values=hours_options, state="readonly", width=27)
        
        # Create calendar event button
        self.schedule_btn = ttk.Button(self.notification_frame, text="Create Calendar Event",
                                       command=self.create_calendar_event)
        self.schedule_btn.grid(row=4, column=0, columnspan=2, pady=10)
        
        # New Authentication button (initially hidden)
        self.new_auth_btn = ttk.Button(self.notification_frame, text="New Authentication",
                                       command=self.reset_authentication)
        self.new_auth_btn.grid(row=5, column=0, columnspan=2, pady=5)
        self.new_auth_btn.grid_remove()  # Hide initially
        
        # Initially disable notification options
        self.toggle_notification_options()
        
    def toggle_hours_dropdown(self, event=None):
        """Show/hide hours dropdown based on days selection"""
        if self.days_before_var.get() == "On the day":
            self.hours_label.grid(row=3, column=0, sticky=tk.W, pady=5)
            self.hours_dropdown.grid(row=3, column=1, pady=5, sticky=tk.W)
        else:
            self.hours_label.grid_remove()
            self.hours_dropdown.grid_remove()
    
    def toggle_notification_options(self):
        """Enable/disable notification options based on checkbox"""
        state = 'normal' if self.notify_var.get() else 'disabled'
        self.event_title_entry.config(state=state)
        self.days_dropdown.config(state='readonly' if self.notify_var.get() else 'disabled')
        self.hours_dropdown.config(state='readonly' if self.notify_var.get() else 'disabled')
        self.schedule_btn.config(state=state)
        
    def convert_time(self):
        """Convert the input datetime from source timezone to Turkey timezone"""
        try:
            # Get all input values
            year = int(self.year_entry.get())
            month = int(self.month_entry.get())
            day = int(self.day_entry.get())
            hour = int(self.hour_entry.get())
            minute = int(self.minute_entry.get())
            time_format = self.format_var.get()
            
            # Validate month and day ranges
            if not (1 <= month <= 12):
                raise ValueError("Month must be between 1 and 12")
            if not (1 <= day <= 31):
                raise ValueError("Day must be between 1 and 31")
            if not (0 <= minute <= 59):
                raise ValueError("Minute must be between 0 and 59")
            
            # Handle AM/PM conversion to 24-hour format
            if time_format == "AM":
                if not (1 <= hour <= 12):
                    raise ValueError("Hour must be between 1 and 12 for AM/PM format")
                if hour == 12:
                    hour = 0  # 12 AM is 00:00 in 24-hour
            elif time_format == "PM":
                if not (1 <= hour <= 12):
                    raise ValueError("Hour must be between 1 and 12 for AM/PM format")
                if hour != 12:
                    hour += 12  # Add 12 for PM (except 12 PM stays as 12)
            else:  # 24-hour format
                if not (0 <= hour <= 23):
                    raise ValueError("Hour must be between 0 and 23 for 24-hour format")
            
            # Create a naive datetime object (no timezone info)
            naive_dt = datetime(year, month, day, hour, minute)
            
            # Get the selected source timezone
            selected_tz_name = self.timezone_var.get()
            source_tz_string = self.timezone_map[selected_tz_name]
            source_tz = pytz.timezone(source_tz_string)
            
            # Localize the datetime to the source timezone
            try:
                source_dt = source_tz.localize(naive_dt, is_dst=None)
            except pytz.exceptions.AmbiguousTimeError:
                source_dt = source_tz.localize(naive_dt, is_dst=True)
            except pytz.exceptions.NonExistentTimeError:
                source_dt = source_tz.localize(naive_dt, is_dst=False)
            
            # Convert to Turkey timezone (Europe/Istanbul)
            turkey_tz = pytz.timezone('Europe/Istanbul')
            converted_dt = source_dt.astimezone(turkey_tz)
            
            # Store for calendar event creation
            self.source_datetime = source_dt
            self.converted_datetime = converted_dt
            
            # Get current time in Turkey timezone for countdown
            current_time = datetime.now(turkey_tz)
            
            # Calculate the time difference for countdown
            time_diff = converted_dt - current_time
            
            # Extract days, hours, and minutes from the time difference
            total_seconds = int(time_diff.total_seconds())
            is_past = total_seconds < 0
            total_seconds = abs(total_seconds)
            
            days = total_seconds // 86400
            hours = (total_seconds % 86400) // 3600
            minutes = (total_seconds % 3600) // 60
            
            # Display the results
            self.result_text.config(state='normal')
            self.result_text.delete(1.0, tk.END)
            
            # Format: day/month/year hour:minute timezone
            given_date_str = source_dt.strftime('%d/%m/%Y %H:%M')
            timezone_abbr = source_dt.strftime('%Z')
            self.result_text.insert(tk.END, f"Given date: {given_date_str} {timezone_abbr}\n\n")
            
            # Format: day/month/year hour:minute (Turkey timezone)
            turkey_date_str = converted_dt.strftime('%d/%m/%Y %H:%M')
            self.result_text.insert(tk.END, f"Given date in Turkey timezone: {turkey_date_str}\n\n")
            
            # Countdown display
            if is_past:
                self.result_text.insert(tk.END, f"This date was {days} days, {hours} hours, {minutes} minutes ago")
            else:
                self.result_text.insert(tk.END, f"Remaining Time: {days} days, {hours} hours, {minutes} minutes")
            
            self.result_text.config(state='disabled')
            
            # Show notification options only if date is in the future
            if not is_past:
                self.notification_frame.grid()
                # Show "New Authentication" button if token.json exists
                if os.path.exists('token.json'):
                    self.new_auth_btn.grid()
                else:
                    self.new_auth_btn.grid_remove()
            else:
                self.notification_frame.grid_remove()
            
        except ValueError as e:
            messagebox.showerror("Invalid Input", str(e))
        except Exception as e:
            messagebox.showerror("Error", f"An error occurred: {str(e)}")
    
    def get_google_service(self):
        """Authenticate and return Google API services (Gmail and Calendar)"""
        creds = None
        
        # Token file stores the user's access and refresh tokens
        if os.path.exists('token.json'):
            creds = Credentials.from_authorized_user_file('token.json', SCOPES)
        
        # If there are no valid credentials, let the user log in
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                # Show authorization dialog
                auth_dialog = AuthorizationDialog(self.root)
                
                # Check if user cancelled immediately
                if auth_dialog.cancelled:
                    return None
                
                # Use the client secret file provided
                try:
                    flow = InstalledAppFlow.from_client_secrets_file(
                        'client_secret_48477614205-auuqdv3jutddo5eh0n3j225ap267m5h5.apps.googleusercontent.com.json', 
                        SCOPES)
                    
                    # Try to run the local server and open browser
                    import threading
                    import webbrowser
                    
                    # Get the authorization URL
                    flow.redirect_uri = flow._OOB_REDIRECT_URI if hasattr(flow, '_OOB_REDIRECT_URI') else 'urn:ietf:wg:oauth:2.0:oob'
                    
                    # Run in a separate thread to avoid blocking
                    def run_auth():
                        try:
                            nonlocal creds
                            creds = flow.run_local_server(port=0, open_browser=True)
                            auth_dialog.close()
                        except Exception as e:
                            print(f"Authorization error: {e}")
                    
                    auth_thread = threading.Thread(target=run_auth, daemon=True)
                    auth_thread.start()
                    
                    # Wait for the dialog window
                    self.root.wait_window(auth_dialog.dialog)
                    
                    # Check if user cancelled
                    if auth_dialog.cancelled:
                        return None
                    
                    # Wait for auth thread to complete
                    auth_thread.join(timeout=2)
                    
                except Exception as e:
                    auth_dialog.close()
                    raise e
            
            # Save the credentials for the next run
            if creds:
                with open('token.json', 'w') as token:
                    token.write(creds.to_json())
        
        calendar_service = build('calendar', 'v3', credentials=creds)
        return calendar_service
    
    def create_calendar_event(self):
        """Create a Google Calendar event with email reminder"""
        if not self.notify_var.get():
            messagebox.showwarning("Warning", "Please check the calendar reminder checkbox first")
            return
        
        event_title = self.event_title_entry.get().strip()
        if not event_title:
            messagebox.showerror("Error", "Please enter an event title")
            return
        
        if not self.converted_datetime:
            messagebox.showerror("Error", "Please convert a date first")
            return
        
        try:
            # Get calendar service
            calendar_service = self.get_google_service()
            
            # Check if user cancelled authorization
            if calendar_service is None:
                return
            
            # Calculate reminder time based on user selection
            days_before = self.days_before_var.get()
            if days_before == "On the day":
                # Reminder in hours
                hours_before = int(self.hours_before_var.get())
                reminder_minutes = hours_before * 60
            else:
                # Reminder in days
                days = int(days_before.split()[0])
                reminder_minutes = days * 24 * 60
            
            # Format event start and end times (RFC3339 format)
            event_start = self.converted_datetime.isoformat()
            # Event duration: 1 hour
            event_end = (self.converted_datetime + timedelta(hours=1)).isoformat()
            
            # Create event body with email reminder
            event = {
                'summary': event_title,
                'description': f'Created by Date Converter\n\nOriginal time: {self.source_datetime.strftime("%d/%m/%Y %H:%M %Z")}\nTurkey time: {self.converted_datetime.strftime("%d/%m/%Y %H:%M")}',
                'start': {
                    'dateTime': event_start,
                    'timeZone': 'Europe/Istanbul',
                },
                'end': {
                    'dateTime': event_end,
                    'timeZone': 'Europe/Istanbul',
                },
                'reminders': {
                    'useDefault': False,
                    'overrides': [
                        {'method': 'email', 'minutes': reminder_minutes},
                        {'method': 'popup', 'minutes': reminder_minutes},
                    ],
                },
            }
            
            # Insert the event into the primary calendar
            created_event = calendar_service.events().insert(calendarId='primary', body=event).execute()
            
            # Calculate when the reminder will be sent
            reminder_time = self.converted_datetime - timedelta(minutes=reminder_minutes)
            reminder_str = reminder_time.strftime('%d/%m/%Y %H:%M')
            
            messagebox.showinfo("Success!", 
                              f"Calendar event created successfully!\n\n"
                              f"Event: {event_title}\n"
                              f"Date: {self.converted_datetime.strftime('%d/%m/%Y %H:%M')} (Turkey Time)\n"
                              f"Reminder: {reminder_str}\n\n"
                              f"You will receive an email reminder from Google Calendar.\n"
                              f"The program can now be closed - Google will handle the reminder!")
            
            # Show the "New Authentication" button after successful event creation
            self.new_auth_btn.grid()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to create calendar event:\n{str(e)}\n\nMake sure you've enabled the Google Calendar API in your Google Cloud Console.")
    
    def reset_authentication(self):
        """Remove saved authentication and force re-authentication"""
        try:
            # Ask for confirmation
            confirm = messagebox.askyesno("Confirm", 
                                         "This will log you out and require re-authentication.\n\n"
                                         "Are you sure you want to continue?")
            if not confirm:
                return
            
            # Remove the token file
            if os.path.exists('token.json'):
                os.remove('token.json')
                messagebox.showinfo("Success", 
                                  "Authentication cleared!\n\n"
                                  "Next time you create a calendar event, "
                                  "you'll be asked to sign in again.")
                # Hide the button again
                self.new_auth_btn.grid_remove()
            else:
                messagebox.showinfo("Info", "No saved authentication found.")
                
        except Exception as e:
            messagebox.showerror("Error", f"Failed to clear authentication:\n{str(e)}")

def main():
    """Main function to run the application"""
    root = tk.Tk()
    app = DateTimeConverter(root)
    root.mainloop()

if __name__ == "__main__":
    main()