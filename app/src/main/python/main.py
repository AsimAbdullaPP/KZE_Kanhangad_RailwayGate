class OutputCapture:
    def __init__(self, output_capture):
        self.output_capture = output_capture

    def write(self, message):
        self.output_capture(message)

    def flush(self):
        pass


def run_application(output_capture, cache_dir):
    import requests
    import sys
    from bs4 import BeautifulSoup
    from datetime import datetime, timedelta
    import re, os, glob
    from prettytable import PrettyTable
    import textwrap
    import json
    from java import jclass
    Log = jclass("android.util.Log")
    Log.d("CacheDirPath", f"Cache directory path: {cache_dir}")
    Log.d("Entered", "Run Application")

    sys.stdout = OutputCapture(output_capture)

    # Function to be called when button is clicked
    def AppFunction():
        Log.d("Entered", "AppFunction")
        def collect_train_details():
            #global filtered_train_numbers_to_java
            def get_html(url):
                Log.d("Entered", "get_html")
                response = requests.get(url)
                if response.status_code == 200:
                    return response.text
                else:
                    output_capture.write(f"Failed to retrieve page: {response.status_code}")
                    return None

            def is_time_in_window(current, start, end):
                """Check if current time is between start and end, handling midnight crossover"""
                if start <= end:
                    return start <= current <= end
                else:
                    return current >= start or current <= end

            def parse_trains(html, target_time, from_or_to, order):
                Log.d("Entered", "parse_trains")
                if html != True:  # that is True is not assigned manually (have no html content), so we need to access cached data

                    soup = BeautifulSoup(html, 'html.parser')
                    rows = soup.select('tr')[1:]
                    trains = []
                    days_map = {
                        "Su": 7,
                        "Mo": 8,
                        "Tu": 9,
                        "We": 10,
                        "Th": 11,
                        "Fr": 12,
                        "Sa": 13
                    }
                    today = datetime.today().strftime('%a')
                    target_day = today[:2]

                    if target_day not in days_map:
                        raise ValueError(
                            "Invalid day. Please provide a valid day abbreviation (Su, Mo, Tu, We, Th, Fr, Sa).")

                    target_day_index = days_map[target_day]

                    for row in rows:
                        columns = row.find_all('td')
                        if len(columns) >= 14:
                            if columns[0].text.strip() in ['Su', 'Mo', 'Tu', 'We', 'Th', 'Fr']:
                                continue

                            if columns[target_day_index].text.strip() == 'Y':
                                train_info = {
                                    "number": columns[0].text.strip(),
                                    "name": columns[1].text.strip(),
                                    "source": columns[2].text.strip(),
                                    "departure": columns[3].text.strip(),
                                    "destination": columns[4].text.strip(),
                                    "arrival": columns[5].text.strip(),
                                    "Travel_Time": columns[6].text.strip()
                                }
                                if order == 'primary':
                                    trains.append(train_info)
                                else:
                                    if from_or_to == 'from':
                                        train_numbers = [train['number'] for train in from_khd_trains]
                                        if train_info['number'] not in train_numbers:
                                            trains.append(train_info)
                                    elif from_or_to == 'to':
                                        train_numbers = [train['number'] for train in to_khd_trains]
                                        if train_info['number'] not in train_numbers:
                                            trains.append(train_info)

                    filename = f"train_details_cache_{date}_{order}_{from_or_to}.json"
                    Log.d("CacheDirPath", f"{filename} not exists")
                    cache_file_path = os.path.join(cache_dir_path, filename)
                    with open(cache_file_path, 'w') as cache_file:
                        trains_json = json.dumps(trains, indent=4)
                        cache_file.write(trains_json)

                else:  # if file exists, no need of a fresh web request, use the file.
                    # Read the JSON string from the file
                    filename = f"train_details_cache_{date}_{order}_{from_or_to}.json"
                    Log.d("CacheDirPath", f"{filename} exists")

                    cache_file_path = os.path.join(cache_dir_path, filename)
                    with open(cache_file_path, 'r') as cache_file:
                        trains_json = cache_file.read()
                    # Convert the JSON string back to a list
                    trains = json.loads(trains_json)
                    Log.d("trains", str(trains))

                filtered_trains = []
                target_time = datetime.strptime(target_time, "%H:%M").time()

                for train in trains:
                    try:
                        departure_time_str = train['departure']
                        arrival_time_str = train['arrival']

                        if departure_time_str and ':' in departure_time_str and len(departure_time_str) == 5:
                            departure_time = datetime.strptime(departure_time_str, "%H:%M").time()
                        else:
                            output_capture.write(
                                f"Invalid departure time format for train {train['name']}: {departure_time_str}")
                            continue

                        if arrival_time_str and ':' in arrival_time_str and len(arrival_time_str) == 5:
                            arrival_time = datetime.strptime(arrival_time_str, "%H:%M").time()
                        else:
                            output_capture.write(
                                f"Invalid arrival time format for train {train['name']}: {arrival_time_str}")
                            continue

                        if order == 'primary':
                            if from_or_to == 'from':  # all based on departure
                                delayed_departure_time = (datetime.combine(datetime.today(), departure_time) + timedelta(minutes=30)).time()
                                early_departure_time = (datetime.combine(datetime.today(), departure_time) - timedelta(minutes=60)).time()
                                delayed_arrival_time = (datetime.combine(datetime.today(), departure_time) + timedelta(minutes=28)).time()  # reaches 2 min before departure
                                early_arrival_time = (datetime.combine(datetime.today(), departure_time) - timedelta(minutes=62)).time()
                            elif from_or_to == 'to':  # all based on arrival
                                delayed_departure_time = (datetime.combine(datetime.today(), arrival_time) + timedelta(minutes=32)).time()  # departs after 2 mins of arrival
                                early_departure_time = (datetime.combine(datetime.today(), arrival_time) - timedelta(minutes=58)).time()
                                delayed_arrival_time = (datetime.combine(datetime.today(), arrival_time) + timedelta(minutes=30)).time()
                                early_arrival_time = (datetime.combine(datetime.today(), arrival_time) - timedelta(minutes=60)).time()

                            if from_or_to == 'from':
                                if is_time_in_window(target_time, early_departure_time, delayed_departure_time):
                                    filtered_trains.append(train)
                            elif from_or_to == 'to':
                                if is_time_in_window(target_time, early_arrival_time, delayed_arrival_time):
                                    filtered_trains.append(train)
                        # considers one hour late
                        # if train is coming from kannur to ksd directly, everything is calculated based on kasargod arrival
                        if order == 'secondary':
                            if from_or_to == 'from':  # all based on ksd arrival time
                                delayed_departure_time = (datetime.combine(datetime.today(), arrival_time) + timedelta(minutes=60)).time()  # add less,as arrival of ksd itself is about 20 minutes from khd
                                early_departure_time = (datetime.combine(datetime.today(), arrival_time) - timedelta(minutes=90)).time()
                                delayed_arrival_time = (datetime.combine(datetime.today(), arrival_time) + timedelta(minutes=60)).time()
                                early_arrival_time = (datetime.combine(datetime.today(), arrival_time) - timedelta(minutes=90)).time()
                            elif from_or_to == 'to':  # all based on ksd departure time
                                delayed_departure_time = (datetime.combine(datetime.today(), departure_time) + timedelta(minutes=60)).time()  # add less,as arrival of ksd itself is about 20 minutes from khd
                                early_departure_time = (datetime.combine(datetime.today(), departure_time) - timedelta(minutes=90)).time()
                                delayed_arrival_time = (datetime.combine(datetime.today(), departure_time) + timedelta(minutes=60)).time()
                                early_arrival_time = (datetime.combine(datetime.today(), departure_time) - timedelta(minutes=90)).time()

                            if from_or_to == 'from':
                                train_numbers = [train_num['number'] for train_num in from_khd_trains]
                                if train['number'] not in train_numbers:
                                    if is_time_in_window(target_time, early_departure_time, delayed_departure_time):
                                        filtered_trains.append(train)
                            elif from_or_to == 'to':
                                train_numbers = [train_num['number'] for train_num in to_khd_trains]
                                if train['number'] not in train_numbers:
                                    if is_time_in_window(target_time, early_arrival_time, delayed_arrival_time):
                                        filtered_trains.append(train)

                    except ValueError as e:
                        print(f"Error parsing time for train {train['name']}: {e}")
                        output_capture.write(f"Error parsing time for train {train['name']}: {e}")

                return filtered_trains

            source1_station = 'Kanhangad-KZE'
            destination1_station = 'Kasaragod-KGQ'

            source2_station = 'Kasaragod-KGQ'
            destination2_station = 'Kanhangad-KZE'
            target_time = current_time

            global from_khd, to_khd
            from_khd = []
            to_khd = []

            from_khd_url = f"https://etrain.info/trains/{source1_station}-to-{destination1_station}?date={date}"  # from khd to ksd
            to_khd_url = f"https://etrain.info/trains/{source2_station}-to-{destination2_station}?date={date}"  # ksd to khd

            filename = f"train_details_cache_{date}_primary_from.json"
            cache_file_path = os.path.join(cache_dir_path, filename)
            if not os.path.exists(cache_file_path):
                from_html_content = get_html(from_khd_url)
            else:
                from_html_content = True

            filename = f"train_details_cache_{date}_primary_to.json"
            cache_file_path = os.path.join(cache_dir_path, filename)
            if not os.path.exists(cache_file_path):
                to_html_content = get_html(to_khd_url)
            else:
                to_html_content = True

            from_khd_trains = []
            to_khd_trains = []
            if from_html_content:
                from_khd_trains = parse_trains(from_html_content, target_time, 'from', 'primary')
            if to_html_content:
                to_khd_trains = parse_trains(to_html_content, target_time, 'to', 'primary')

            kannur_to_ksd_url = f"https://etrain.info/trains/CAN-to-KGQ?date={date}"  # from kannur to ksd
            ksd_to_kannur_url = f"https://etrain.info/trains/KGQ-to-CAN?date={date}"  # ksd to kannur

            filename = f"train_details_cache_{date}_secondary_from.json"
            cache_file_path = os.path.join(cache_dir_path, filename)
            if not os.path.exists(cache_file_path):
                kannur_to_ksd_html = get_html(kannur_to_ksd_url)
            else:
                kannur_to_ksd_html = True

            filename = f"train_details_cache_{date}_secondary_to.json"
            cache_file_path = os.path.join(cache_dir_path, filename)
            if not os.path.exists(cache_file_path):
                ksd_to_kannur_html = get_html(ksd_to_kannur_url)
            else:
                ksd_to_kannur_html = True

            if kannur_to_ksd_html:
                kannur_to_ksd_trains = parse_trains(kannur_to_ksd_html, target_time, 'from', 'secondary')
            if ksd_to_kannur_html:
                ksd_to_kannur_trains = parse_trains(ksd_to_kannur_html, target_time, 'to', 'secondary')

            # json not being used now, backup.
            # kannur_to_ksd = f"https://trainticketapi.railyatri.in/api/trains-between-station-with-sa.json?from=CAN&to=KGQ&dateOfJourney={date}"
            # ksd_to_kannur = f"https://trainticketapi.railyatri.in/api/trains-between-station-with-sa.json?from=KGQ&to=CAN&dateOfJourney={date}"

            scheduled_trains = from_khd_trains + to_khd_trains + ksd_to_kannur_trains + kannur_to_ksd_trains

            #filtered_train_numbers_to_java = [train['number'] for train in scheduled_trains]

            #Log.d("filtered_train_numbers_to_java", str(scheduled_trains))
            #Log.d("filtered_train_numbers_to_java", str(filtered_train_numbers_to_java))

            if not from_html_content and not to_html_content and not kannur_to_ksd_html and not ksd_to_kannur_html:
                print("Failed to retrieve train information.")
                output_capture.write("Failed to retrieve train information.")

            return from_khd_trains, to_khd_trains, kannur_to_ksd_trains, ksd_to_kannur_trains, scheduled_trains

        def find_gate_status(from_khd, to_khd):
            Log.d("Entered", "find_gate_status")
            train_numbers = from_khd + to_khd
            day = 0

            global iqbal_status_as_of, kushal_status_as_of, filtered_train_numbers_to_java
            filtered_train_numbers_to_java = []
            iqbal_status_as_of = None
            kushal_status_as_of = None

            iqbal_gate_state = "OPEN"
            iqbal_gate_msg = "Default"
            kushal_gate_state = "OPEN"
            kushal_gate_msg = "Default"
            train_data = {}
            kottikulam_train_snapshots = []
            table = PrettyTable()

            def is_kottikulam_station(station_name='', station_code=''):
                if str(station_code or '').strip().upper() == 'KQK':
                    return True
                cleaned = re.sub(r'[^A-Za-z0-9\s]', ' ', str(station_name or '')).upper()
                return bool(re.search(r'\bKOT+IK+ULAM\b', cleaned))

            def _kqk_shift_hhmm(hhmm, delta_minutes):
                try:
                    dt = datetime.strptime(str(hhmm).strip(), '%H:%M') + timedelta(minutes=delta_minutes)
                    return dt.strftime('%H:%M')
                except (ValueError, TypeError):
                    return None

            def _kqk_is_time_between(current_hhmm, start_hhmm, end_hhmm):
                if start_hhmm <= end_hhmm:
                    return start_hhmm <= current_hhmm <= end_hhmm
                return current_hhmm >= start_hhmm or current_hhmm <= end_hhmm

            def evaluate_kottikulam_gate(snapshots, from_khd_list, to_khd_list, now_hhmm):
                kqk_state = 'OPEN'
                kqk_msg = 'No active train near Kotikulam'
                kqk_closed_times = []
                kqk_open_times = []
                kqk_closed_trains = []

                for snap_train_number, snap_data, raw_status in snapshots:
                    raw_status_str = str(raw_status if raw_status is not None else 'N/A')
                    raw_status_lower = raw_status_str.lower()
                    is_live = 'as of few seconds ago' in raw_status_lower
                    is_na = raw_status_str.strip() in ('', 'N/A')
                    mins_ago = None
                    if not is_live and not is_na:
                        status_digits = re.findall(r'\d+', raw_status_str)
                        if status_digits:
                            mins_ago = int(status_digits[0])

                    if snap_train_number in from_khd_list:
                        dir_suffix = ' (toward Kasaragod)'
                    elif snap_train_number in to_khd_list:
                        dir_suffix = ' (toward Kannur)'
                    else:
                        dir_suffix = ''

                    cur_name = snap_data.get('current_station_name', 'N/A')
                    cur_code = snap_data.get('current_station_code', 'N/A')
                    cur_dist = snap_data.get('distance_from_source', 'N/A')
                    cur_info_list = [
                        info.get('readable_message', '')
                        for info in (snap_data.get('current_location_info') or [])
                        if isinstance(info, dict)
                    ]
                    cur_info_lower = ' '.join(cur_info_list).lower()

                    ns_info = snap_data.get('next_stoppage_info') or {}
                    ns_name = ns_info.get('next_stoppage', 'N/A')
                    ns_code = ns_info.get('next_stoppage_code', '')
                    ns_time_diff = str(ns_info.get('next_stoppage_time_diff', 'N/A'))
                    ns_digits = re.findall(r'\d+', ns_time_diff)
                    reaches_in = int(ns_digits[0]) if ns_digits else None

                    train_kqk_state = 'OPEN'
                    train_kqk_msg = None

                    # Case 1: Train is currently at Kotikulam (KQK)
                    if is_kottikulam_station(cur_name, cur_code):
                        km_match = re.search(r'\b(\d+)\s+kilometers?\s+ahead\s+of\b', cur_info_lower)
                        km_ahead = int(km_match.group(1)) if km_match else None
                        if is_live:
                            if km_ahead is not None and km_ahead >= 2:
                                train_kqk_state = 'OPEN'
                                train_kqk_msg = f'Train departed from Kotikulam and passed the gate{dir_suffix}'
                            elif km_ahead == 1:
                                train_kqk_state = 'CLOSED'
                                train_kqk_msg = f'Train is crossing Kotikulam gate{dir_suffix}'
                            else:
                                train_kqk_state = 'CLOSED'
                                train_kqk_msg = f'Train is at Kotikulam station{dir_suffix}'
                        else:
                            if km_ahead is not None and km_ahead >= 2 and 'departed' in cur_info_lower:
                                train_kqk_state = 'OPEN'
                                train_kqk_msg = f'Train may have already passed Kotikulam gate{dir_suffix}'
                            else:
                                cur_eta = snap_data.get('eta', 'N/A')
                                cur_etd = snap_data.get('etd', 'N/A')
                                win_start = _kqk_shift_hhmm(cur_eta, -3) if cur_eta not in ('N/A', '', None) else _kqk_shift_hhmm(cur_etd, -5)
                                win_end = _kqk_shift_hhmm(cur_etd, 3) if cur_etd not in ('N/A', '', None) else _kqk_shift_hhmm(cur_eta, 6)
                                if win_start and win_end:
                                    if _kqk_is_time_between(now_hhmm, win_start, win_end):
                                        train_kqk_state = 'CLOSED'
                                        train_kqk_msg = f'Train may be at or crossing Kotikulam station{dir_suffix}'
                                    else:
                                        train_kqk_state = 'OPEN'
                                        train_kqk_msg = f'Train may have passed Kotikulam gate{dir_suffix}'
                                else:
                                    train_kqk_state = 'CLOSED'
                                    train_kqk_msg = f'Train may still be at Kotikulam station. Check info{dir_suffix}'

                    # Case 2: Kotikulam (KQK) is the next scheduled stop
                    elif is_kottikulam_station(ns_name, ns_code):
                        kqk_eta = 'N/A'
                        kqk_etd = 'N/A'
                        for st in (snap_data.get('upcoming_stations') or []):
                            if isinstance(st, dict) and is_kottikulam_station(st.get('station_name'), st.get('station_code')):
                                kqk_eta = st.get('eta', 'N/A')
                                kqk_etd = st.get('etd', 'N/A')
                                break

                        if reaches_in is not None and reaches_in <= 10:
                            if is_live or is_na:
                                train_kqk_state = 'CLOSED'
                                train_kqk_msg = f'Train reaches Kotikulam in {reaches_in} mins{dir_suffix}'
                            elif mins_ago is not None:
                                if (reaches_in - mins_ago) <= 0:
                                    train_kqk_state = 'CLOSED'
                                    train_kqk_msg = f'Train may be crossing Kotikulam gate. Was {reaches_in} mins away {mins_ago} mins ago{dir_suffix}'
                                else:
                                    win_start = _kqk_shift_hhmm(kqk_eta, -3) if kqk_eta not in ('N/A', '', None) else None
                                    win_end = _kqk_shift_hhmm(kqk_etd, 3) if kqk_etd not in ('N/A', '', None) else (_kqk_shift_hhmm(kqk_eta, 6) if kqk_eta not in ('N/A', '', None) else None)
                                    if win_start and win_end:
                                        if _kqk_is_time_between(now_hhmm, win_start, win_end):
                                            train_kqk_state = 'CLOSED'
                                            train_kqk_msg = f'Train may be at or crossing Kotikulam gate{dir_suffix}'
                                        else:
                                            train_kqk_state = 'OPEN'
                                            train_kqk_msg = f'Train yet to reach or may have passed Kotikulam gate{dir_suffix}'
                                    else:
                                        train_kqk_state = 'CLOSED'
                                        train_kqk_msg = f'Train is nearing Kotikulam station{dir_suffix}'
                            else:
                                train_kqk_state = 'CLOSED'
                                train_kqk_msg = f'Train is nearing Kotikulam station{dir_suffix}'
                        elif reaches_in is None and kqk_eta not in ('N/A', '', None):
                            win_start = _kqk_shift_hhmm(kqk_eta, -3)
                            win_end = _kqk_shift_hhmm(kqk_etd, 3) if kqk_etd not in ('N/A', '', None) else _kqk_shift_hhmm(kqk_eta, 6)
                            if win_start and win_end and _kqk_is_time_between(now_hhmm, win_start, win_end):
                                train_kqk_state = 'CLOSED'
                                train_kqk_msg = f'Train may be at or crossing Kotikulam gate{dir_suffix}'

                    # Case 3: Non-stop train passing through Kotikulam (KQK)
                    else:
                        kqk_non_stop_dist = None
                        for st in (snap_data.get('upcoming_stations') or []):
                            if not isinstance(st, dict):
                                continue
                            for ns in (st.get('non_stops') or []):
                                if isinstance(ns, dict) and is_kottikulam_station(ns.get('station_name'), ns.get('station_code')):
                                    kqk_non_stop_dist = ns.get('distance_from_source')
                                    break
                            if kqk_non_stop_dist is not None:
                                break
                        if kqk_non_stop_dist is not None:
                            try:
                                dist_to_kqk = float(kqk_non_stop_dist) - float(cur_dist)
                                if 0 <= dist_to_kqk:
                                    if is_live and dist_to_kqk <= 5.0:
                                        train_kqk_state = 'CLOSED'
                                        train_kqk_msg = f'Non-stop train is {dist_to_kqk:.1f} km from Kotikulam{dir_suffix}'
                                    elif mins_ago is not None and mins_ago >= 5 and dist_to_kqk <= 10.0:
                                        train_kqk_state = 'CLOSED'
                                        train_kqk_msg = f'Non-stop train was {dist_to_kqk:.1f} km from Kotikulam ({mins_ago} mins ago){dir_suffix}'
                            except (TypeError, ValueError):
                                pass

                    if train_kqk_state == 'CLOSED':
                        if kqk_state != 'CLOSED':
                            kqk_state = 'CLOSED'
                            kqk_msg = train_kqk_msg
                        kqk_closed_times.append(raw_status_str)
                        kqk_closed_trains.append(snap_train_number)
                    else:
                        kqk_open_times.append(raw_status_str)
                        if kqk_state != 'CLOSED' and train_kqk_msg:
                            kqk_msg = train_kqk_msg

                def _kqk_pick_time(time_list):
                    if not time_list:
                        return 'N/A'
                    if any('as of few seconds ago' in t.lower() for t in time_list):
                        return 'As of few seconds ago'
                    digits_list = []
                    for t in time_list:
                        if t != 'N/A':
                            found = re.findall(r'\d+', t)
                            if found:
                                digits_list.append(int(found[0]))
                    return min(digits_list) if digits_list else 'N/A'

                if kqk_closed_times:
                    kqk_time_label = _kqk_pick_time(kqk_closed_times)
                    kqk_status_label = f"{kqk_time_label} (mins) - ({', '.join(kqk_closed_trains)})"
                else:
                    kqk_time_label = _kqk_pick_time(kqk_open_times)
                    kqk_status_label = f"{kqk_time_label} (mins)"

                return kqk_state, kqk_msg, kqk_status_label
            # feb 20
            def iterate_more_days(actual_data, train_number):
                def get_train_data(day):
                    """Fetch train data for a given day."""
                    url = f"https://livestatus.railyatri.in/api/v3/train_eta_data/{train_number}/1.json?start_day={day}"
                    response = requests.get(url)
                    return response.json()

                data = actual_data
                day = 0  # Start from day 0
                days_iterated = 0  # Track how many times we've incremented the day

                # **First Condition: If the train hasn't started, iterate up to day 3**
                while days_iterated < 3 and (
                        "Train hasn't started yet" in data.get('new_message', 'N/A') or
                        "Incorrect Start Day" in data.get('new_message', 'N/A') or
                        "Train hasn't started yet" in data.get('title', 'N/A') or
                        "Incorrect Start Day" in data.get('title', 'N/A')
                ):
                    day += 1
                    days_iterated += 1
                    data = get_train_data(day)  # Fetch new data after incrementing the day

                # **Second Condition: Check Kanhangad distance if we haven't already reached day 3**
                if days_iterated < 3:
                    current_location_temp = data.get('current_station_name', 'N/A')
                    current_location_temp_dist_from_src = data.get('distance_from_source', 'N/A')
                    next_stoppage_info_temp = data.get('next_stoppage_info', {})
                    next_stop_temp = next_stoppage_info_temp.get('next_stoppage', 'N/A')
                    stops = ["CHANDERA", "TRIKARPUR", "PAYYANUR", 'CHARVATTUR', 'NILESHWAR', 'KANHANGAD', 'BEKAL FORT', 'KOTIKULAM', 'KALANAD HALT', 'KASARAGOD', "KUMBLA","UPPALA"]
                    #if 'KANHANGAD' not in current_location_temp and 'KANHANGAD' not in next_stop_temp:
                    if not any(stop in (current_location_temp + next_stop_temp) for stop in stops):
                        if current_location_temp != 'N/A' or next_stop_temp != 'N/A':
                            upcoming_stations_temp = data.get('upcoming_stations', [])
                            if upcoming_stations_temp:
                                for station_temp in upcoming_stations_temp:
                                    if 'KANHANGAD' in station_temp.get("station_name", ''):
                                        khd_distance_from_src = station_temp.get('distance_from_source', 'N/A')

                                        # Convert distances safely
                                        try:
                                            current_location_temp_dist_from_src = int(current_location_temp_dist_from_src)
                                            khd_distance_from_src = int(khd_distance_from_src)
                                        except ValueError:
                                            continue  # Skip invalid distances

                                        diff_in_dist = khd_distance_from_src - current_location_temp_dist_from_src
                                        # this means, train is too far away, may be we are checking on wrong starting day
                                        if diff_in_dist > 500 and days_iterated < 3:
                                            day += 1
                                            days_iterated += 1
                                            data = get_train_data(day)  # Fetch new data after incrementing
                Log.d(f"Days iterated for {train_number}", str(day))
                return data


            if any(train_numbers):
                for train_number in train_numbers:
                    url = f"https://livestatus.railyatri.in/api/v3/train_eta_data/{train_number}/1.json?start_day={day}"
                    response = requests.get(url)
                    data = response.json()
                    message = data.get('new_message', 'N/A')
                    Log.d("Currently checking for", train_number)
                    ## new feb 20
                    new_data = iterate_more_days(data, train_number)
                    data = new_data
                    ## feb 20 end
                    kottikulam_train_snapshots.append((train_number, data, data.get('status_as_of', 'N/A')))

                    train_name = data.get('train_name', 'N/A')
                    status_as_of = data.get('status_as_of', 'N/A')
                    # this general eta and etd refers to current location eta and etd
                    # upcoming eta and etd are extracted few lines after
                    eta = data.get('eta', 'N/A')
                    etd = data.get('etd', 'N/A')

                    if etd not in ['N/A', '']:
                        etd_datetime = datetime.strptime(etd, '%H:%M')
                        etd_plus_two = etd_datetime + timedelta(minutes=2)
                        etd_plus_three = etd_datetime + timedelta(minutes=3)
                        etd_plus_five = etd_datetime + timedelta(minutes=5)
                        etd_plus_8 = etd_datetime + timedelta(minutes=8)
                        etd = etd_datetime.strftime('%H:%M')
                        etd_plus_two = etd_plus_two.strftime('%H:%M')
                        etd_plus_three = etd_plus_three.strftime('%H:%M')
                        etd_plus_five = etd_plus_five.strftime('%H:%M')
                        etd_plus_8 = etd_plus_8.strftime('%H:%M')
                    else:
                        etd_plus_two = 'N/A'
                        etd_plus_three = 'N/A'
                        etd_plus_five = 'N/A'
                        etd_plus_8 = 'N/A'

                    if eta not in ['N/A', '']:
                        eta_datetime = datetime.strptime(eta, '%H:%M')
                        eta_plus_two = eta_datetime + timedelta(minutes=2)
                        eta_plus_three = eta_datetime + timedelta(minutes=3)
                        eta_plus_five = eta_datetime + timedelta(minutes=5)
                        eta_plus_8 = eta_datetime + timedelta(minutes=8)
                        eta_minus_3 = eta_datetime - timedelta(minutes=3)
                        eta = eta_datetime.strftime('%H:%M')
                        eta_plus_two = eta_plus_two.strftime('%H:%M')
                        eta_plus_three = eta_plus_three.strftime('%H:%M')
                        eta_plus_five = eta_plus_five.strftime('%H:%M')
                        eta_plus_8 = eta_plus_8.strftime('%H:%M')
                        eta_minus_3 = eta_minus_3.strftime('%H:%M')
                    else:
                        eta_plus_two = 'N/A'
                        eta_plus_three = 'N/A'
                        eta_plus_five = 'N/A'
                        eta_plus_8 = 'N/A'
                        eta_minus_3 = 'N/A'

                    Log.d(f"etd for {train_number}", etd)
                    Log.d(f"eta for {train_number}", eta)
                    #Log.d(f"etd_plus_two for {train_number}", etd_plus_two)
                    #Log.d(f"etd_plus_three for {train_number}", etd_plus_three)
                    #Log.d(f"etd_plus_five for {train_number}", etd_plus_five)

                    if status_as_of != 'N/A' and not "As of few seconds ago" in status_as_of:
                        digits = re.findall(r'\d+', status_as_of)
                        if digits:
                            status_as_of = digits[0]

                    bubble_msg = data.get('bubble_message', 'N/A')
                    current_location = data.get('current_station_name', 'N/A')
                    current_station_distance_from_source = data.get('distance_from_source', 'N/A')
                    current_location_info = [info.get('readable_message', 'N/A') for info in
                                             data.get('current_location_info', [])]
                    #current_location_info_str = textwrap.fill(', '.join(current_location_info), width=50)
                    current_location_info_str = str(current_location_info)
                    #current_location_info_str = "\n".join(current_location_info)


                    next_stoppage_info = data.get('next_stoppage_info', {})
                    next_stoppage = next_stoppage_info.get('next_stoppage', 'N/A')
                    next_stoppage_in = next_stoppage_info.get('next_stoppage_time_diff', 'N/A')
                    if next_stoppage_in != 'N/A' and re.findall(r'\d+', next_stoppage_in):
                        next_stoppage_in = re.findall(r'\d+', next_stoppage_in)[0]

                    upcoming_stations = data.get('upcoming_stations', [])

                    first_upcoming_non_stop_station = 'N/A'
                    first_upcoming_non_stop_station_distance_src = 'N/A'
                    next_stoppage_distance_src = 'N/A'
                    if upcoming_stations:
                        for station in upcoming_stations:
                            if station.get("station_name") == next_stoppage:
                                next_stoppage_distance_src = station.get('distance_from_source', 'N/A')
                                upcoming_station_etd = station.get("etd", 'N/A')
                                upcoming_station_eta = station.get("eta", 'N/A')

                                if upcoming_station_etd not in ['N/A', '']:
                                    upcoming_station_etd_datetime = datetime.strptime(upcoming_station_etd, '%H:%M')
                                    upcoming_station_etd_plus_two = upcoming_station_etd_datetime + timedelta(minutes=2)
                                    upcoming_station_etd_plus_three = upcoming_station_etd_datetime + timedelta(minutes=3)
                                    upcoming_station_etd_plus_5 = upcoming_station_etd_datetime + timedelta(minutes=5)
                                    upcoming_station_etd_plus_12 = upcoming_station_etd_datetime + timedelta(minutes=12)
                                    upcoming_station_etd_plus_8 = upcoming_station_etd_datetime + timedelta(minutes=8)
                                    upcoming_station_etd = upcoming_station_etd_datetime.strftime('%H:%M')
                                    upcoming_station_etd_plus_two = upcoming_station_etd_plus_two.strftime('%H:%M')
                                    upcoming_station_etd_plus_three = upcoming_station_etd_plus_three.strftime('%H:%M')
                                    upcoming_station_etd_plus_5 = upcoming_station_etd_plus_5.strftime('%H:%M')
                                    upcoming_station_etd_plus_8 = upcoming_station_etd_plus_8.strftime('%H:%M')
                                    upcoming_station_etd_plus_12 = upcoming_station_etd_plus_12.strftime('%H:%M')
                                else:
                                    upcoming_station_etd_plus_two = 'N/A'
                                    upcoming_station_etd_plus_three = 'N/A'
                                    upcoming_station_etd_plus_5 = 'N/A'
                                    upcoming_station_etd_plus_8 = 'N/A'
                                    upcoming_station_etd_plus_12 = 'N/A'

                                if upcoming_station_eta not in ['N/A', '']:
                                    upcoming_station_eta_datetime = datetime.strptime(upcoming_station_eta, '%H:%M')
                                    upcoming_station_eta_plus_two = upcoming_station_eta_datetime + timedelta(minutes=2)
                                    upcoming_station_eta_plus_three = upcoming_station_eta_datetime + timedelta(minutes=3)
                                    upcoming_station_eta_plus_12 = upcoming_station_eta_datetime + timedelta(minutes=12)
                                    upcoming_station_eta_plus_8 = upcoming_station_eta_datetime + timedelta(minutes=8)
                                    upcoming_station_eta_minus_3 = upcoming_station_eta_datetime - timedelta(minutes=3)
                                    upcoming_station_eta = upcoming_station_eta_datetime.strftime('%H:%M')
                                    upcoming_station_eta_plus_two = upcoming_station_eta_plus_two.strftime('%H:%M')
                                    upcoming_station_eta_plus_three = upcoming_station_eta_plus_three.strftime('%H:%M')
                                    upcoming_station_eta_plus_8 = upcoming_station_eta_plus_8.strftime('%H:%M')
                                    upcoming_station_eta_plus_12 = upcoming_station_eta_plus_12.strftime('%H:%M')
                                    upcoming_station_eta_minus_3 = upcoming_station_eta_minus_3.strftime('%H:%M')
                                else:
                                    upcoming_station_eta_plus_two = 'N/A'
                                    upcoming_station_eta_plus_three = 'N/A'
                                    upcoming_station_eta_plus_8 = 'N/A'
                                    upcoming_station_eta_plus_12 = 'N/A'
                                    upcoming_station_eta_minus_3 = 'N/A'

                                Log.d(f"upcoming_station_etd for {train_number}", upcoming_station_etd)
                                Log.d(f"upcoming_station_eta for {train_number}", upcoming_station_eta)
                                break

                        non_stops_upcoming = upcoming_stations[0].get('non_stops', [])
                        if non_stops_upcoming:
                            first_upcoming_non_stop_station = non_stops_upcoming[0].get('station_name', 'N/A')
                            first_upcoming_non_stop_station_distance_src = non_stops_upcoming[0].get(
                                'distance_from_source',
                                'N/A')

                    else:
                        upcoming_station_etd = 'N/A'
                        upcoming_station_etd_plus_two = 'N/A'
                        upcoming_station_etd_plus_three = 'N/A'
                        upcoming_station_etd_plus_8 = 'N/A'
                        upcoming_station_etd_plus_5 = 'N/A'
                        upcoming_station_etd_plus_12 = 'N/A'
                        upcoming_station_eta = 'N/A'
                        upcoming_station_eta_plus_two = 'N/A'
                        upcoming_station_eta_plus_three = 'N/A'
                        upcoming_station_eta_plus_8 = 'N/A'
                        upcoming_station_eta_plus_12 = 'N/A'
                        upcoming_station_eta_minus_3 = 'N/A'

                    previous_stations = data.get('previous_stations', [])
                    first_previous_station = 'N/A'
                    first_previous_non_stop_station = 'N/A'
                    first_previous_non_stop_station_distance_src = 'N/A'
                    first_previous_station_distance_src = 'N/A'
                    if previous_stations:
                        first_previous_station = previous_stations[-1].get('station_name', 'N/A')
                        first_previous_station_distance_src = previous_stations[-1].get('distance_from_source', 'N/A')
                        non_stops_previous = previous_stations[-1].get('non_stops', [])
                        if non_stops_previous:
                            first_previous_non_stop_station = non_stops_previous[-1].get('station_name', 'N/A')
                            first_previous_non_stop_station_distance_src = non_stops_previous[-1].get(
                                'distance_from_source', 'N/A')

                    train_data[train_number] = {
                        "Train Number": train_number,
                        "Train Name": train_name,
                        "message": message,
                        "Status as of": status_as_of,
                        "Current Location": current_location,
                        "Current Station distance from src": current_station_distance_from_source,
                        "eta": eta,  # expected arrival
                        "eta_plus_two": eta_plus_two,
                        "eta_plus_three": eta_plus_three,
                        "eta_plus_five": eta_plus_five,
                        "eta_plus_8": eta_plus_8,
                        "etd": etd,  # expected departure
                        "etd_plus_two": etd_plus_two,
                        "etd_plus_three": etd_plus_three,
                        "etd_plus_five": etd_plus_five,
                        "etd_plus_8": etd_plus_8,
                        "Current Location Info": current_location_info_str,
                        "Upcoming Station": next_stoppage,
                        "Upcoming Station distance from src": next_stoppage_distance_src,
                        "upcoming_station_eta": upcoming_station_eta,
                        "upcoming_station_eta_plus_two": upcoming_station_eta_plus_two,
                        "upcoming_station_eta_plus_three": upcoming_station_eta_plus_three,
                        "upcoming_station_etd_plus_5": upcoming_station_etd_plus_5,
                        "upcoming_station_eta_plus_8": upcoming_station_eta_plus_8,
                        "upcoming_station_eta_plus_12": upcoming_station_eta_plus_12,
                        "upcoming_station_etd": upcoming_station_etd,
                        "upcoming_station_etd_plus_two": upcoming_station_etd_plus_two,
                        "upcoming_station_etd_plus_three": upcoming_station_etd_plus_three,
                        "upcoming_station_etd_plus_8": upcoming_station_etd_plus_8,
                        "upcoming_station_etd_plus_12": upcoming_station_etd_plus_12,
                        "upcoming_station_eta_minus_3": upcoming_station_eta_minus_3,
                        "Next Stoppage_reaches_in": next_stoppage_in,
                        "First Upcoming Non-Stop Station": first_upcoming_non_stop_station,
                        "Distance from src to FUNS": first_upcoming_non_stop_station_distance_src,
                        "First Previous Station": first_previous_station,
                        "Previous Station distance from src": first_previous_station_distance_src,
                        "First Previous Non-Stop Station": first_previous_non_stop_station,
                        "Distance from src to PUNS": first_previous_non_stop_station_distance_src,
                        "Bubble msg": bubble_msg
                    }
                    day = 0
                temp_iqbal_status_as_of = []
                temp_kushal_status_as_of = []
                all_temp_status_as_of = []
                iqbal_status_of_written = False
                kushal_status_of_written = False
                iqbal_all_closed_status_as_of_only = []
                kushal_all_closed_status_as_of_only = []
                iqbal_all_open_status_as_of_only = []
                kushal_all_open_status_as_of_only = []
                iqbal_all_closed_trains_only = []
                kushal_all_closed_trains_only = []

                iqbal_status_as_of_previous_iteration = "OPEN"
                kushal_status_as_of_previous_iteration = "OPEN"
                iqbal_reset_after_iteration = 'OPEN'
                kushal_reset_after_iteration = 'OPEN'

                for train_number, details in train_data.items():

                    Log.d("Current Location Info", str(details['Current Location Info']))

                    if details['Current Location'] == 'N/A' and details['Upcoming Station'] == 'N/A':
                        filtered_train_numbers_to_java.append(details['Train Number'])

                    if re.match(r'^KANHANGAD.*$', details['Current Location']):
                        # first add to scope trains that need to be sent to java
                        filtered_train_numbers_to_java.append(details['Train Number'])
                        # if in station, open prior gate without any consideration
                        if train_number in to_khd:
                            if iqbal_gate_state != 'CLOSED':
                                iqbal_gate_state = 'OPEN'
                                iqbal_gate_msg = 'Train passed iqbal gate'
                        elif train_number in from_khd:
                            if kushal_gate_state != 'CLOSED':
                                kushal_gate_state = 'OPEN'
                                kushal_gate_msg = 'Train passed kushalnagar gate'

                        # if in station, decide coming gate with few consideration
                        # a) updated few seconds ago?
                        if details['Status as of'] == 'As of few seconds ago':
                            if train_number in to_khd:
                                print(details['Current Location Info'])
                                if re.search(r'\b([1]\d*)\s+kilometers\s+ahead\s+of\s+kanhangad\b',
                                             details['Current Location Info']):

                                    if kushal_gate_state == 'OPEN':
                                        kushal_gate_state = 'CLOSED'
                                        kushal_gate_msg = 'Train is crossing the gate. Ready to open the gate'
                                        kushal_reset_after_iteration = 'CLOSED'
                                elif re.search(
                                        r'\b([2-9]|10)\s+kilometers\s+ahead\s+of\s+kanhangad\b',
                                        details['Current Location Info']):
                                    if kushal_gate_state == 'OPEN':
                                        kushal_gate_state = 'OPEN'
                                        kushal_gate_msg = 'Train departed from Kanhangad and passed the gate'
                                else:
                                    kushal_gate_state = 'CLOSED'
                                    kushal_gate_msg = 'Train reached kanhangad station'
                                    kushal_reset_after_iteration = 'CLOSED'

                            elif train_number in from_khd:
                                if re.search(
                                        r'\b([1]\d*)\s+kilometers\s+ahead\s+of\s+kanhangad\b',
                                        details['Current Location Info']):
                                    if iqbal_gate_state == 'OPEN':
                                        iqbal_gate_state = 'CLOSED'
                                        iqbal_gate_msg = 'Train is crossing the gate. Ready to open the gate'
                                        iqbal_reset_after_iteration = 'CLOSED'

                                elif re.search(r'\b([2-9]|10)\s+kilometers\s+ahead\s+of\s+kanhangad\b',
                                               details['Current Location Info']):
                                    if iqbal_gate_state == 'OPEN':
                                        iqbal_gate_state = 'OPEN'
                                        iqbal_gate_msg = 'Train departed from Kanhangad and passed the gate'
                                else:
                                    iqbal_gate_state = 'CLOSED'
                                    iqbal_gate_msg = 'Train reached Kanhangad station'
                                    iqbal_reset_after_iteration = 'CLOSED'
                        # b) updated few minutes ago?, then decide based on expected departure time
                        elif details['Status as of'] not in ['N/A', '']:
                            if details['Status as of'].isdigit():
                                etd = details['etd']
                                if etd not in ['N/A', '']:
                                    # checking if current time exceeded departure time
                                    if current_time >= details['etd']:
                                        if 'Departed from kanhangad' in details['Current Location Info'] and re.search(
                                                r'\b([1-9]|10)\s+kilometers\s+ahead\s+of\s+kanhangad\b',
                                                details['Current Location Info']):
                                            if train_number in to_khd:
                                                if kushal_status_as_of_previous_iteration != 'CLOSED':
                                                    kushal_gate_state = 'OPEN'
                                                    kushal_gate_msg = 'Train may already passed. Ready to open the gate'
                                            if train_number in from_khd:
                                                if iqbal_status_as_of_previous_iteration != 'CLOSED':
                                                    iqbal_gate_state = 'OPEN'
                                                    iqbal_gate_msg = 'Train may already passed. Ready to open the gate'
                                        elif details['etd'] not in ['N/A', ''] and current_time > details['etd_plus_three']:
                                            if current_time > details['etd_plus_8']:  # open everything
                                                if iqbal_status_as_of_previous_iteration != 'CLOSED':
                                                    iqbal_gate_state = 'OPEN'
                                                if kushal_status_as_of_previous_iteration != 'CLOSED':
                                                    kushal_gate_state = 'OPEN'
                                            else:
                                                # atleast 4 later from departure time
                                                if train_number in to_khd and iqbal_status_as_of_previous_iteration != 'CLOSED':
                                                    iqbal_gate_state = 'OPEN'
                                                    iqbal_gate_msg = 'Train may have passed the gate few mins ago'
                                                elif train_number in from_khd and kushal_status_as_of_previous_iteration != 'CLOSED':
                                                    kushal_gate_state = 'OPEN'
                                                    kushal_gate_msg = 'Train may have passed the gate few mins ago'
                                                # Newly added - feb 14
                                                if current_time <= details['etd_plus_five']:
                                                    if train_number in to_khd:
                                                        if kushal_status_as_of_previous_iteration != 'CLOSED':
                                                            kushal_gate_state = 'CLOSED'
                                                            kushal_gate_msg = 'Train may pass soon'
                                                            kushal_reset_after_iteration = 'CLOSED'
                                                    if train_number in from_khd:
                                                        if iqbal_status_as_of_previous_iteration != 'CLOSED':
                                                            iqbal_gate_state = 'CLOSED'
                                                            iqbal_gate_msg = 'Train may pass soon'
                                                            iqbal_reset_after_iteration = 'CLOSED'
                                                ####
                                                elif current_time == details['etd_plus_8']:
                                                    if train_number in to_khd:
                                                        if kushal_status_as_of_previous_iteration != 'CLOSED':
                                                            kushal_gate_state = 'OPEN'
                                                            kushal_gate_msg = 'Train may have passed the gate few mins ago'
                                                    if train_number in from_khd:
                                                        if iqbal_status_as_of_previous_iteration != 'CLOSED':
                                                            iqbal_gate_state = 'OPEN'
                                                            iqbal_gate_msg = 'Train may have passed the gate few mins ago'
                                                elif current_time < details['etd_plus_8']:
                                                    if train_number in to_khd:
                                                        if kushal_status_as_of_previous_iteration != 'CLOSED':
                                                            kushal_gate_state = 'OPEN'
                                                            kushal_gate_msg = 'Train might just passed'
                                                            kushal_reset_after_iteration = 'CLOSED'
                                                    if train_number in from_khd:
                                                        if iqbal_status_as_of_previous_iteration != 'CLOSED':
                                                            iqbal_gate_state = 'OPEN'
                                                            iqbal_gate_msg = 'Train might just passed'
                                                            iqbal_reset_after_iteration = 'CLOSED'

                                        else:
                                            if train_number in to_khd:
                                                if kushal_status_as_of_previous_iteration != 'CLOSED':
                                                    kushal_gate_state = 'CLOSED'
                                                    kushal_gate_msg = 'Train is at kanhangad station'
                                                    kushal_reset_after_iteration = 'CLOSED'
                                            if train_number in from_khd:
                                                if iqbal_status_as_of_previous_iteration != 'CLOSED':
                                                    iqbal_gate_state = 'CLOSED'
                                                    iqbal_gate_msg = 'Train is at kanhangad station'
                                                    iqbal_reset_after_iteration = 'CLOSED'
                                    else:
                                        if train_number in to_khd:
                                            if kushal_status_as_of_previous_iteration != 'CLOSED':
                                                kushal_gate_state = 'CLOSED'
                                                kushal_gate_msg = 'Train is at kanhangad station'
                                                kushal_reset_after_iteration = 'CLOSED'
                                        if train_number in from_khd:
                                            if iqbal_status_as_of_previous_iteration != 'CLOSED':
                                                iqbal_gate_state = 'CLOSED'
                                                iqbal_gate_msg = 'Train is at kanhangad station'
                                                iqbal_reset_after_iteration = 'CLOSED'
                                else:
                                    if train_number in to_khd:
                                        if kushal_status_as_of_previous_iteration != 'CLOSED':
                                            kushal_gate_state = 'CLOSED'
                                            kushal_gate_msg = 'Train is at kanhangad station'
                                            kushal_reset_after_iteration = 'CLOSED'
                                    if train_number in from_khd:
                                        if iqbal_status_as_of_previous_iteration != 'CLOSED':
                                            iqbal_gate_state = 'CLOSED'
                                            iqbal_gate_msg = 'Train is at kanhangad station'
                                            iqbal_reset_after_iteration = 'CLOSED'
                            else:
                                if train_number in to_khd:
                                    if kushal_status_as_of_previous_iteration != 'CLOSED':
                                        kushal_gate_state = 'CLOSED'
                                        kushal_gate_msg = 'Train is at kanhangad station'
                                        kushal_reset_after_iteration = 'CLOSED'
                                if train_number in from_khd:
                                    if iqbal_status_as_of_previous_iteration != 'CLOSED':
                                        iqbal_gate_state = 'CLOSED'
                                        iqbal_gate_msg = 'Train is at kanhangad station'
                                        iqbal_reset_after_iteration = 'CLOSED'

                        else:
                            if train_number in to_khd:
                                if kushal_status_as_of_previous_iteration != 'CLOSED':
                                    kushal_gate_state = 'CLOSED'
                                    kushal_gate_msg = 'Train still may be at kanhangad station. Check info'
                                    kushal_reset_after_iteration = 'CLOSED'
                            if train_number in from_khd:
                                if iqbal_status_as_of_previous_iteration != 'CLOSED':
                                    iqbal_gate_state = 'CLOSED'
                                    iqbal_gate_msg = 'Train still may be at kanhangad station. Check info'
                                    iqbal_reset_after_iteration = 'CLOSED'

                    # UPCOMING STATION LOGIC
                    elif re.match(r'^KANHANGAD.*$', details['Upcoming Station']):
                        filtered_train_numbers_to_java.append(details['Train Number'])

                        if train_number in to_khd:
                            if int(details['Next Stoppage_reaches_in']) <= 10:
                                if details['Status as of'] == 'As of few seconds ago' or details['Status as of'] == 'N/A':
                                    if iqbal_status_as_of_previous_iteration == 'OPEN':
                                        iqbal_gate_state = 'CLOSED'
                                        iqbal_gate_msg = f'Train reaches khd in {details["Next Stoppage_reaches_in"]} mins'
                                        iqbal_reset_after_iteration = 'CLOSED'
                                    if int(details['Next Stoppage_reaches_in']) == 1:
                                        if kushal_status_as_of_previous_iteration == 'OPEN':
                                            kushal_gate_state = 'CLOSED'
                                            kushal_gate_msg = f'Train is arriving Kanhangad in 1 min'
                                            kushal_reset_after_iteration = 'CLOSED'
                                elif re.search(r'\b(\d+)\s+mins\s+ago\b', details['Status as of']):
                                    match = re.search(r'\b(\d+)\s+mins\s+ago\b', details['Status as of'])
                                    status_as_of_min = int(match.group(1))
                                    if (int(details['Next Stoppage_reaches_in']) - status_as_of_min) <= 0:
                                        if iqbal_status_as_of_previous_iteration == 'OPEN':  # only if not closed by previous iteration
                                            iqbal_gate_state = 'OPEN'
                                            iqbal_gate_msg = f'Train probably passed the gate'
                                        if kushal_status_as_of_previous_iteration == 'OPEN':
                                            kushal_gate_state = 'CLOSED'
                                            kushal_gate_msg = f"Train may be crossing the gate.\nTrain was {details['Next Stoppage_reaches_in']} minutes away as of {details['Status as of']} mins ago."
                                            kushal_reset_after_iteration = 'CLOSED'
                                    elif details['upcoming_station_eta'] not in ['N/A', '']:
                                        # atleast 3 mins from arrival
                                        if current_time <= details['upcoming_station_eta_plus_two']:
                                            if iqbal_status_as_of_previous_iteration == 'OPEN':
                                                iqbal_gate_state = 'CLOSED'
                                                iqbal_gate_msg = f'Train yet to reach kanhangad station.'
                                                iqbal_reset_after_iteration = 'CLOSED'
                                        else:
                                            if iqbal_status_as_of_previous_iteration == 'OPEN':
                                                iqbal_gate_state = 'OPEN'
                                                iqbal_gate_msg = f'Train probably reached kanhangad, passed the gate.'
                                            if details['upcoming_station_etd'] not in ['N/A', '']:
                                                if details['upcoming_station_etd'] < current_time < details['upcoming_station_etd_plus_three']:
                                                    if kushal_status_as_of_previous_iteration == 'OPEN':
                                                        kushal_gate_state = 'CLOSED'
                                                        kushal_gate_msg = f"Train may be crossing the gate.\nTrain was {details['Next Stoppage_reaches_in']} minutes away as of {details['Status as of']} mins ago."
                                                        kushal_reset_after_iteration = 'CLOSED'
                                                # NEWLY ADDED CONDITIONAL LOGIC
                                                elif current_time < details['upcoming_station_etd'] and current_time > details['upcoming_station_eta_minus_3']:
                                                    if kushal_status_as_of_previous_iteration == 'OPEN':
                                                        kushal_gate_state = 'CLOSED'
                                                        kushal_gate_msg = f"Train may cross soon.\nTrain was {details['Next Stoppage_reaches_in']} minutes away as of {details['Status as of']} mins ago."
                                                        kushal_reset_after_iteration = 'CLOSED'
                                                # NEWLY ADDED CONDITIONAL LOGIC
                                                else:
                                                    if kushal_status_as_of_previous_iteration == 'OPEN':
                                                        kushal_gate_state = 'OPEN'
                                                        kushal_gate_msg = f"Train may already passed.\nTrain was {details['Next Stoppage_reaches_in']} minutes away as of {details['Status as of']} mins ago."

                                            else:  # else determine based on eta
                                                upcoming_station_eta_datetime = datetime.strptime(upcoming_station_eta, '%H:%M')
                                                upcoming_station_eta_plus_six = upcoming_station_eta_datetime + timedelta(minutes=6)
                                                upcoming_station_eta_plus_six = upcoming_station_eta_plus_six.strftime('%H:%M')
                                                if details['upcoming_station_eta'] < current_time < upcoming_station_eta_plus_six:
                                                    if kushal_status_as_of_previous_iteration == 'OPEN':
                                                        kushal_gate_state = 'CLOSED'
                                                        kushal_gate_msg = f"Train may be crossing the gate.\nTrain was {details['Next Stoppage_reaches_in']} minutes away as of {details['Status as of']} mins ago."
                                                        kushal_reset_after_iteration = 'CLOSED'
                                                        # else is open anyway by default, train yet to reach, right?
                                    else:
                                        if iqbal_status_as_of_previous_iteration == 'OPEN':
                                            iqbal_gate_state = 'CLOSED'
                                            iqbal_gate_msg = f'Train is nearer to kanhangad station.'
                                            iqbal_reset_after_iteration = 'CLOSED'
                                else:
                                    # upcoming_station_etd = datetime.strptime(details['upcoming_station_etd'], '%H:%M') if upcoming_station_etd != 'N/A' else 'N/A'
                                    upcoming_station_etd = details['upcoming_station_etd']
                                    upcoming_station_eta = details['upcoming_station_eta']

                                    # atleast 4 mins from arrival
                                    if upcoming_station_eta not in ['N/A', '']:
                                        if current_time <= details['upcoming_station_eta_plus_two']:
                                            if iqbal_status_as_of_previous_iteration == 'OPEN':
                                                iqbal_gate_state = 'CLOSED'
                                                iqbal_gate_msg = f'Train yet to reach kanhangad station.'
                                                iqbal_reset_after_iteration = 'CLOSED'
                                        else:
                                            if iqbal_status_as_of_previous_iteration == 'OPEN':
                                                iqbal_gate_state = 'OPEN'
                                                iqbal_gate_msg = f'Train probably reached kanhangad, passed the gate.'

                                        if upcoming_station_etd not in ['N/A', '']:
                                            if details['upcoming_station_etd'] < current_time < details['upcoming_station_etd_plus_three']:
                                                if kushal_status_as_of_previous_iteration == 'OPEN':
                                                    kushal_gate_state = 'CLOSED'
                                                    kushal_gate_msg = f"Train may be crossing the gate.\nTrain was {details['Next Stoppage_reaches_in']} minutes away as of {details['Status as of']} mins ago."
                                                    kushal_reset_after_iteration = 'CLOSED'
                                                    # else is open anyway by default, train yet to reach, right?
                                            # NEWLY ADDED CONDITIONAL LOGIC
                                            elif current_time < details['upcoming_station_etd'] and current_time > details['upcoming_station_eta_minus_3']:
                                                if kushal_status_as_of_previous_iteration == 'OPEN':
                                                    kushal_gate_state = 'CLOSED'
                                                    kushal_gate_msg = f"Train may cross soon.\nTrain was {details['Next Stoppage_reaches_in']} minutes away as of {details['Status as of']} mins ago."
                                                    kushal_reset_after_iteration = 'CLOSED'
                                            # NEWLY ADDED CONDITIONAL LOGIC
                                            else:
                                                if kushal_status_as_of_previous_iteration == 'OPEN':
                                                    kushal_gate_state = 'OPEN'
                                                    kushal_gate_msg = f"Train may already passed.\nTrain was {details['Next Stoppage_reaches_in']} minutes away as of {details['Status as of']} mins ago."""


                                        else:  # else determine based on eta
                                            upcoming_station_eta_datetime = datetime.strptime(upcoming_station_eta, '%H:%M')
                                            upcoming_station_eta_plus_six = upcoming_station_eta_datetime + timedelta(minutes=6)
                                            upcoming_station_eta_plus_six = upcoming_station_eta_plus_six.strftime('%H:%M')
                                            if details['upcoming_station_eta'] < current_time < upcoming_station_eta_plus_six:
                                                if kushal_status_as_of_previous_iteration == 'OPEN':
                                                    kushal_gate_state = 'CLOSED'
                                                    kushal_gate_msg = f"Train may be crossing the gate.\nTrain was {details['Next Stoppage_reaches_in']} minutes away as of {details['Status as of']} mins ago."
                                                    kushal_reset_after_iteration = 'CLOSED'
                                                    # else is open anyway by default, train yet to reach, right?
                                    else:
                                        if iqbal_status_as_of_previous_iteration == 'OPEN':
                                            iqbal_gate_state = 'CLOSED'
                                            iqbal_gate_msg = f'Train is nearer to kanhangad station.'
                                            iqbal_reset_after_iteration = 'CLOSED'

                        elif train_number in from_khd:
                            if int(details['Next Stoppage_reaches_in']) <= 10:
                                if details['Status as of'] == 'As of few seconds ago' or details['Status as of'] == 'N/A':
                                    if kushal_status_as_of_previous_iteration == 'OPEN':
                                        kushal_gate_state = 'CLOSED'
                                        kushal_gate_msg = f'Train reaches khd in {details["Next Stoppage_reaches_in"]} mins'
                                        kushal_reset_after_iteration = 'CLOSED'
                                    if int(details['Next Stoppage_reaches_in']) == 1:
                                        if iqbal_status_as_of_previous_iteration == 'OPEN':
                                            iqbal_gate_state = 'CLOSED'
                                            iqbal_gate_msg = 'Train is arriving Kanhangad in 1 min'
                                            iqbal_reset_after_iteration = 'CLOSED'

                                elif re.search(r'\b(\d+)\s+mins\s+ago\b', details['Status as of']):
                                    match = re.search(r'\b(\d+)\s+mins\s+ago\b', details['Status as of'])
                                    status_as_of_min = int(match.group(1))
                                    if (int(details['Next Stoppage_reaches_in']) - status_as_of_min) <= 0:
                                        if kushal_status_as_of_previous_iteration == 'OPEN':
                                            kushal_gate_state = 'OPEN'
                                            kushal_gate_msg = f'Train probably passed the gate'
                                        if iqbal_status_as_of_previous_iteration == 'OPEN':
                                            iqbal_gate_state = 'CLOSED'
                                            iqbal_gate_msg = f"Train may be crossing the gate.\nTrain was {details['Next Stoppage_reaches_in']} minutes away as of {details['Status as of']} mins ago."
                                            iqbal_reset_after_iteration = 'CLOSED'

                                    elif details['upcoming_station_eta'] not in ['N/A', '']:
                                        # atleast 3 mins from arrival
                                        if current_time <= details['upcoming_station_eta_plus_two']:
                                            if kushal_status_as_of_previous_iteration == 'OPEN':
                                                kushal_gate_state = 'CLOSED'
                                                kushal_gate_msg = f'Train yet to reach kanhangad station.'
                                                kushal_reset_after_iteration = 'CLOSED'
                                        else:
                                            if kushal_status_as_of_previous_iteration == 'OPEN':
                                                kushal_gate_state = 'OPEN'
                                                kushal_gate_msg = f'Train probably reached kanhangad, passed the gate.'
                                            if details['upcoming_station_etd'] not in ['N/A', '']:
                                                # Below logic does not consider if current_time less than departure time,
                                                # because in such case iqbal gate is surely open by default
                                                if details['upcoming_station_etd'] < current_time < details['upcoming_station_etd_plus_three']:
                                                    if iqbal_status_as_of_previous_iteration == 'OPEN':
                                                        iqbal_gate_state = 'CLOSED'
                                                        iqbal_gate_msg = f"Train may be crossing the gate.\nTrain was {details['Next Stoppage_reaches_in']} minutes away as of {details['Status as of']} mins ago."
                                                        iqbal_reset_after_iteration = 'CLOSED'
                                                        # else is open anyway by default, train yet to reach, right?
                                                # NEWLY ADDED CONDITIONAL LOGIC
                                                elif current_time < details['upcoming_station_etd'] and current_time > details['upcoming_station_eta_minus_3']:
                                                    if iqbal_status_as_of_previous_iteration == 'OPEN':
                                                        iqbal_gate_state = 'CLOSED'
                                                        iqbal_gate_msg = f"Train may cross soon.\nTrain was {details['Next Stoppage_reaches_in']} minutes away as of {details['Status as of']} mins ago."
                                                        iqbal_reset_after_iteration = 'CLOSED'
                                                # NEWLY ADDED CONDITIONAL LOGIC
                                                else:
                                                    if iqbal_status_as_of_previous_iteration == 'OPEN':
                                                        iqbal_gate_state = 'OPEN'
                                                        iqbal_gate_msg = f"Train may already passed.\nTrain was {details['Next Stoppage_reaches_in']} minutes away as of {details['Status as of']} mins ago."


                                            else:  # else determine based on eta
                                                upcoming_station_eta_datetime = datetime.strptime(upcoming_station_eta, '%H:%M')
                                                upcoming_station_eta_plus_six = upcoming_station_eta_datetime + timedelta(minutes=6)
                                                upcoming_station_eta_plus_six = upcoming_station_eta_plus_six.strftime('%H:%M')
                                                if details['upcoming_station_eta'] < current_time < upcoming_station_eta_plus_six:
                                                    if iqbal_status_as_of_previous_iteration == 'OPEN':
                                                        iqbal_gate_state = 'CLOSED'
                                                        iqbal_gate_msg = f"Train may be crossing the gate.\nTrain was {details['Next Stoppage_reaches_in']} minutes away as of {details['Status as of']} mins ago."
                                                        iqbal_reset_after_iteration = 'CLOSED'
                                                        # else is open anyway by default, train yet to reach, right?

                                    else:
                                        if kushal_status_as_of_previous_iteration == 'OPEN':
                                            kushal_gate_state = 'CLOSED'
                                            kushal_gate_msg = f'Train is nearer to kanhangad station.'
                                            kushal_reset_after_iteration = 'CLOSED'

                                else:
                                    # upcoming_station_etd = datetime.strptime(details['upcoming_station_etd'], '%H:%M') if upcoming_station_etd != 'N/A' else 'N/A'
                                    upcoming_station_etd = details['upcoming_station_etd']
                                    upcoming_station_eta = details['upcoming_station_eta']

                                    # atleast 4 mins from arrival
                                    if upcoming_station_eta not in ['N/A', '']:
                                        if current_time <= details['upcoming_station_eta_plus_two']:
                                            if kushal_status_as_of_previous_iteration == 'OPEN':
                                                kushal_gate_state = 'CLOSED'
                                                kushal_gate_msg = f'Train yet to reach kanhangad station.'
                                                kushal_reset_after_iteration = 'CLOSED'
                                        else:
                                            if kushal_status_as_of_previous_iteration == 'OPEN':
                                                kushal_gate_state = 'OPEN'
                                                kushal_gate_msg = f'Train probably reached kanhangad, passed the gate.'

                                        if upcoming_station_etd not in ['N/A', '']:
                                            if details['upcoming_station_etd'] < current_time < details['upcoming_station_etd_plus_three']:
                                                if iqbal_status_as_of_previous_iteration == 'OPEN':
                                                    iqbal_gate_state = 'CLOSED'
                                                    iqbal_gate_msg = f"Train may be crossing the gate.\nTrain was {details['Next Stoppage_reaches_in']} minutes away as of {details['Status as of']} mins ago."
                                                    iqbal_reset_after_iteration = 'CLOSED'
                                                    # else is open anyway by default, train yet to reach, right?
                                            # NEWLY ADDED CONDITIONAL LOGIC
                                            elif current_time < details['upcoming_station_etd'] and current_time > details['upcoming_station_eta_minus_3']:
                                                if iqbal_status_as_of_previous_iteration == 'OPEN':
                                                    iqbal_gate_state = 'CLOSED'
                                                    iqbal_gate_msg = f"Train may cross soon.\nTrain was {details['Next Stoppage_reaches_in']} minutes away as of {details['Status as of']} mins ago."
                                                    iqbal_reset_after_iteration = 'CLOSED'
                                            # NEWLY ADDED CONDITIONAL LOGIC
                                            else:
                                                if iqbal_status_as_of_previous_iteration == 'OPEN':
                                                    iqbal_gate_state = 'OPEN'
                                                    iqbal_gate_msg = f"Train may already passed.\nTrain was {details['Next Stoppage_reaches_in']} minutes away as of {details['Status as of']} mins ago."


                                        else:  # else determine based on eta
                                            upcoming_station_eta_datetime = datetime.strptime(upcoming_station_eta, '%H:%M')
                                            upcoming_station_eta_plus_six = upcoming_station_eta_datetime + timedelta(minutes=6)
                                            upcoming_station_eta_plus_six = upcoming_station_eta_plus_six.strftime('%H:%M')
                                            if details['upcoming_station_eta'] < current_time < upcoming_station_eta_plus_six:
                                                if iqbal_status_as_of_previous_iteration == 'OPEN':
                                                    iqbal_gate_state = 'CLOSED'
                                                    iqbal_gate_msg = f"Train may be crossing the gate.\nTrain was {details['Next Stoppage_reaches_in']} minutes away as of {details['Status as of']} mins ago."
                                                    iqbal_reset_after_iteration = 'CLOSED'
                                                    # else is open anyway by default, train yet to reach, right?

                                    else:
                                        if kushal_status_as_of_previous_iteration == 'OPEN':
                                            kushal_gate_state = 'CLOSED'
                                            kushal_gate_msg = f'Train is nearer to kanhangad station.'
                                            kushal_reset_after_iteration = 'CLOSED'

                    else:
                        if re.match(r'^KANHANGAD.*$', details['First Upcoming Non-Stop Station']):
                            filtered_train_numbers_to_java.append(details['Train Number'])

                            distance_to_khd = float(details['Distance from src to FUNS'] - details['Current Station distance from src'])
                            if details['Status as of'] == 'As of few seconds ago':
                                if distance_to_khd <= 5.00:  # this will probably will never happen as both bekal fort and nileswar is more than 5 km away from khd
                                    iqbal_gate_state = 'CLOSED'
                                    iqbal_gate_msg = f'Train is close to Kanhangad in {distance_to_khd} kms'
                                    iqbal_reset_after_iteration = 'CLOSED'
                                    kushal_gate_state = 'CLOSED'
                                    kushal_gate_msg = f'Train is close to Kanhangad in {distance_to_khd} kms'
                                    kushal_reset_after_iteration = 'CLOSED'
                            else:
                                if re.search(r'\b(\d+)\s+mins\s+ago\b', details['Status as of']):
                                    match = re.search(r'\b(\d+)\s+mins\s+ago\b', details['Status as of'])
                                    status_as_of_min = int(match.group(1))
                                    if distance_to_khd <= 10.00 and status_as_of_min >= 5:
                                        if iqbal_gate_state != 'CLOSED':
                                            iqbal_gate_state = 'CLOSED'
                                            iqbal_gate_msg = f'Train is close to Kanhangad in {distance_to_khd} kms'
                                            iqbal_reset_after_iteration = 'CLOSED'
                                        if kushal_gate_state != 'CLOSED':
                                            kushal_gate_state = 'CLOSED'
                                            kushal_gate_msg = f'Train is close to Kanhangad in {distance_to_khd} kms'
                                            kushal_reset_after_iteration = 'CLOSED'

                        else:
                            if train_number in from_khd:
                                if details['Bubble msg'] != 'N/A':
                                    info = details['Bubble msg']
                                    message_type = info.get('message_type')
                                    station_time_msg = info.get('station_time')
                                    if re.match(r'^NILESHWAR.*$', info['station_name']):
                                        if 'Crossed' in message_type or 'Reached' in message_type:
                                            message_type = info.get('message_type')
                                            station_time_msg = info.get('station_time')
                                            if re.match(r'^at \d{2}:\d{2}$', station_time_msg):
                                                station_time = re.match(r'^at \d{2}:\d{2}$', station_time_msg)
                                                current_time_value = datetime.now().strftime('%H:%M')
                                                station_time_value = datetime.strptime('%H:%M', station_time)
                                                time_difference = current_time_value - station_time_value
                                                difference_in_minutes = time_difference.seconds // 60
                                                if difference_in_minutes >= 5:  # reached nileswar more than 5 minutes ago
                                                    if kushal_gate_state != 'CLOSED':
                                                        kushal_gate_state = 'CLOSED'
                                                        kushal_gate_msg = f'Train crossed Nileshwar {difference_in_minutes} mins ago.'
                                                        kushal_reset_after_iteration = 'CLOSED'
                                                elif difference_in_minutes >= 12:
                                                    if iqbal_gate_state != 'CLOSED':
                                                        iqbal_gate_state = 'CLOSED'
                                                        iqbal_gate_msg = f'Train crossed Nileshwar {difference_in_minutes} mins ago.'
                                                        iqbal_reset_after_iteration = 'CLOSED'
                                                    if kushal_gate_state != 'CLOSED':
                                                        kushal_gate_state = 'CLOSED'
                                                        kushal_gate_msg = f'Train crossed Nileshwar {difference_in_minutes} mins ago.'
                                                        kushal_reset_after_iteration = 'CLOSED'
                                            elif re.match(r'^KANHANGAD.*$', info['station_name']):
                                                message_type = info.get('message_type')
                                                station_time_msg = info.get('station_time')

                                                # Extract the number of kilometers
                                                kms_match = re.search(r'\b(\d+)\s+kms\s+to\b', message_type)
                                                kms = int(kms_match.group(1)) if kms_match and kms_match.group(
                                                    1).isdigit() else 'N/A'

                                                # Extract the number of minutes
                                                reach_min_match = re.search(r'\bReaching\s+in\s+(\d+)\s+min\b',
                                                                            station_time_msg)
                                                reach_min = int(reach_min_match.group(
                                                    1)) if reach_min_match and reach_min_match.group(
                                                    1).isdigit() else 'N/A'

                                                if reach_min <= 10:
                                                    kushal_gate_state = 'CLOSED'
                                                    kushal_gate_msg = f'Train is {reach_min} mins away from Kanhangad. Distance: {kms} kms.'
                                                    kushal_reset_after_iteration = 'CLOSED'
                                                    if reach_min <= 5:
                                                        if iqbal_gate_state != 'CLOSED':
                                                            iqbal_gate_state = 'CLOSED'
                                                            iqbal_gate_msg = f'Train is {reach_min} mins away from Kanhangad. Distance: {kms} kms.'
                                                            iqbal_reset_after_iteration = 'CLOSED'
                            if train_number in to_khd:
                                if details['Bubble msg'] != 'N/A':
                                    info = details['Bubble msg']
                                    message_type = info.get('message_type')
                                    station_time_msg = info.get('station_time')
                                    if re.match(r'^BEKAL FORT.*$', info['station_name']):
                                        if 'Crossed' in message_type or 'Reached' in message_type:
                                            message_type = info.get('message_type')
                                            station_time_msg = info.get('station_time')
                                            if re.match(r'^at \d{2}:\d{2}$', station_time_msg):
                                                station_time = re.match(r'^at \d{2}:\d{2}$', station_time_msg)
                                                current_time_value = datetime.now().strftime('%H:%M')
                                                station_time_value = datetime.strptime('%H:%M', station_time)
                                                time_difference = current_time_value - station_time_value
                                                difference_in_minutes = time_difference.seconds // 60
                                                if difference_in_minutes >= 5:  # reached bekal fort more than 5 minutes ago
                                                    if iqbal_gate_state != 'CLOSED':
                                                        iqbal_gate_state = 'CLOSED'
                                                        iqbal_gate_msg = f'Train crossed Bekal {difference_in_minutes} mins ago.'
                                                        iqbal_reset_after_iteration = 'CLOSED'
                                                elif difference_in_minutes >= 12:
                                                    if iqbal_gate_state != 'CLOSED':
                                                        iqbal_gate_state = 'CLOSED'
                                                        iqbal_gate_msg = f'Train crossed Bekal {difference_in_minutes} mins ago.'
                                                        iqbal_reset_after_iteration = 'CLOSED'
                                                    if kushal_gate_state != 'CLOSED':
                                                        kushal_gate_state = 'CLOSED'
                                                        kushal_gate_msg = f'Train crossed Bekal {difference_in_minutes} mins ago.'
                                                        kushal_reset_after_iteration = 'CLOSED'
                                            elif re.match(r'^KANHANGAD.*$', info['station_name']):
                                                message_type = info.get('message_type')
                                                station_time_msg = info.get('station_time')

                                                # Extract the number of kilometers
                                                kms_match = re.search(r'\b(\d+)\s+kms\s+to\b', message_type)
                                                kms = int(kms_match.group(1)) if kms_match and kms_match.group(
                                                    1).isdigit() else 'N/A'

                                                # Extract the number of minutes
                                                reach_min_match = re.search(r'\bReaching\s+in\s+(\d+)\s+min\b',
                                                                            station_time_msg)
                                                reach_min = int(
                                                    reach_min_match.group(
                                                        1)) if reach_min_match and reach_min_match.group(
                                                    1).isdigit() else 'N/A'

                                                if reach_min <= 10:
                                                    kushal_gate_state = 'CLOSED'
                                                    kushal_gate_msg = f'Train is {reach_min} mins away from Kanhangad. Distance: {kms} kms.'
                                                    kushal_reset_after_iteration = 'CLOSED'
                                                    if reach_min <= 5:
                                                        if iqbal_gate_state != 'CLOSED':
                                                            iqbal_gate_state = 'CLOSED'
                                                            iqbal_gate_msg = f'Train is {reach_min} mins away from Kanhangad. Distance: {kms} kms.'
                                                            iqbal_reset_after_iteration = 'CLOSED'
                    if iqbal_status_of_written == False:  # iqbal and kushal written are default to false
                        iqbal_status_as_of_previous_iteration = iqbal_gate_state
                        kushal_status_as_of_previous_iteration = kushal_gate_state
                        temp_kushal_status_as_of = [details['Train Number'], kushal_gate_state, kushal_gate_msg, details['Status as of']]
                        temp_iqbal_status_as_of = [details['Train Number'], iqbal_gate_state, iqbal_gate_msg, details['Status as of']]
                    else:
                        # store value of status on each iteration
                        if kushal_status_as_of_previous_iteration != 'CLOSED':
                            kushal_status_as_of_previous_iteration = kushal_gate_state
                            temp_kushal_status_as_of = [details['Train Number'], kushal_gate_state, kushal_gate_msg, details['Status as of']]
                            iqbal_status_of_written = True
                        if iqbal_status_as_of_previous_iteration != 'CLOSED':
                            iqbal_status_as_of_previous_iteration = iqbal_gate_state
                            temp_iqbal_status_as_of = [details['Train Number'], iqbal_gate_state, iqbal_gate_msg, details['Status as of']]
                            kushal_status_of_written = True

                    # collect only status time for both open and closed
                    # this works because this variable will can only be assigned by current train in iteration
                    if iqbal_reset_after_iteration == 'OPEN':
                        iqbal_all_open_status_as_of_only.append(details['Status as of'])
                    if kushal_reset_after_iteration == 'OPEN':
                        kushal_all_open_status_as_of_only.append(details['Status as of'])
                    if iqbal_reset_after_iteration == 'CLOSED':
                        iqbal_all_closed_status_as_of_only.append(details['Status as of'])
                        iqbal_all_closed_trains_only.append(details['Train Number'])
                    if kushal_reset_after_iteration == 'CLOSED':
                        kushal_all_closed_status_as_of_only.append(details['Status as of'])
                        kushal_all_closed_trains_only.append(details['Train Number'])

                    # if everything is unknown, suggest spotting location manually.
                    if details['Current Location'] == 'N/A' and details['Upcoming Station'] == 'N/A' and details['Current Location Info'] == '[]':
                        details['Current Location Info'] = f"We dont have any info of this train, spot this train and identify gate status yourself."
                        #{details['message']} not mentioning in info
                    table.add_row([
                        details['Train Number'],
                        details['Train Name'],
                        details['Current Location'],
                        details['Upcoming Station'],
                        details['Next Stoppage_reaches_in'],
                        details['Current Location Info']
                    ])
                    #Log.d("Table", str(table))
                    #reset to open for the next iteration
                    iqbal_reset_after_iteration = 'OPEN'
                    kushal_reset_after_iteration = 'OPEN'



                Log.d("temp_iqbal_status_as_of", str(temp_iqbal_status_as_of))
                Log.d("temp_kushal_status_as_of", str(temp_kushal_status_as_of))

                if iqbal_all_closed_status_as_of_only:
                    if 'As of few seconds ago' in iqbal_all_closed_status_as_of_only:
                        iqbal_write_time = 'As of few seconds ago'
                    else:
                        all_digits = []
                        for item in iqbal_all_closed_status_as_of_only:
                            if item != 'N/A':
                                digits = re.findall(r'\d+', status_as_of)
                                if digits:
                                    all_digits.append(int(digits[0]))
                        if all_digits:
                            iqbal_write_time = min(all_digits)
                        else:
                            iqbal_write_time = 'N/A'
                elif iqbal_all_open_status_as_of_only:
                    if 'As of few seconds ago' in iqbal_all_open_status_as_of_only:
                        iqbal_write_time = 'As of few seconds ago'
                    else:
                        all_digits = []
                        for item in iqbal_all_open_status_as_of_only:
                            if item != 'N/A':
                                digits = re.findall(r'\d+', status_as_of)
                                if digits:
                                    all_digits.append(int(digits[0]))
                        if all_digits:
                            iqbal_write_time = min(all_digits)
                        else:
                            iqbal_write_time = 'N/A'


                if kushal_all_closed_status_as_of_only:
                    if 'As of few seconds ago' in kushal_all_closed_status_as_of_only:
                        kushal_write_time = 'As of few seconds ago'
                    else:
                        all_digits = []
                        for item in kushal_all_closed_status_as_of_only:
                            if item != 'N/A':
                                digits = re.findall(r'\d+', status_as_of)
                                if digits:
                                    all_digits.append(int(digits[0]))
                        if all_digits:
                            kushal_write_time = min(all_digits)
                        else:
                            kushal_write_time = 'N/A'
                elif kushal_all_open_status_as_of_only:
                    if 'As of few seconds ago' in kushal_all_open_status_as_of_only:
                        kushal_write_time = 'As of few seconds ago'
                    else:
                        all_digits = []
                        for item in kushal_all_open_status_as_of_only:
                            if item != 'N/A':
                                digits = re.findall(r'\d+', status_as_of)
                                if digits:
                                    all_digits.append(int(digits[0]))
                        if all_digits:
                            kushal_write_time = min(all_digits)
                        else:
                            kushal_write_time = 'N/A'

                if iqbal_all_closed_trains_only:
                    iqbal_write_train = f"({', '.join(iqbal_all_closed_trains_only)})"
                else:
                    iqbal_write_train = 'N/A'
                if kushal_all_closed_trains_only:
                    kushal_write_train = f"({', '.join(kushal_all_closed_trains_only)})"
                else:
                    kushal_write_train = 'N/A'

                if iqbal_write_train != 'N/A':
                    iqbal_status_as_of = f'{str(iqbal_write_time)} (mins) - {iqbal_write_train}'
                else:
                    iqbal_status_as_of = f'{str(iqbal_write_time)} (mins)'
                if kushal_write_train != 'N/A':
                    kushal_status_as_of = f'{str(kushal_write_time)} (mins) - {kushal_write_train}'
                else:
                    kushal_status_as_of = f'{str(kushal_write_time)} (mins)'

            global kottikulam_gate_state, kottikulam_gate_msg, kottikulam_status_as_of
            kottikulam_gate_state, kottikulam_gate_msg, kottikulam_status_as_of = evaluate_kottikulam_gate(
                kottikulam_train_snapshots, from_khd, to_khd, current_time
            )

            return iqbal_gate_state, iqbal_gate_msg, kushal_gate_state, kushal_gate_msg, table

        def main(*args):
            global current_time, date, cache_dir_path
            cache_dir_path = cache_dir
            current_time = datetime.now().strftime('%H:%M')
            #current_time = '23:40'
            date = datetime.now().strftime('%Y%m%d')
            #date = '20250220'
            # delete older cache files
            # Loop through all files in the current directory
            for file in glob.glob('*'):
                if file.startswith("train"):
                    file_split = file.split('_')
                    if len(file_split) >= 4:
                        file_date = file.split('_')[3]
                        if file_date != str(date):
                            try:
                                os.remove(file)
                            except OSError as e:
                                m = 1

            global kushal_gate_state, iqbal_gate_state, kottikulam_gate_state
            iqbal_gate_state = 'OPEN'
            kushal_gate_state = 'OPEN'
            kottikulam_gate_state = 'OPEN'
            process_step_1()

        def process_step_1():
            from_khd_trains, to_khd_trains, kannur_to_ksd_trains, ksd_to_kannur_trains, scheduled_trains = collect_train_details()
            from_khd_trains_combined = from_khd_trains + kannur_to_ksd_trains
            to_khd_trains_combined = to_khd_trains + ksd_to_kannur_trains

            # output_capture.write("""Train details collected.
            # Checking status....\n""")
            process_step_2(from_khd_trains_combined, to_khd_trains_combined)

        def process_step_2(from_khd_trains, to_khd_trains):
            from_numbers = []
            to_numbers = []
            for item in from_khd_trains:
                if item['number'] != "" and item['number'] != None:
                    from_numbers.append(item['number'])
            for item in to_khd_trains:
                if item['number'] != "" and item['number'] != None:
                    to_numbers.append(item['number'])

            if from_khd_trains or to_khd_trains:
                iqbal_gate_state, iqbal_gate_msg, kushal_gate_state, kushal_gate_msg, table = find_gate_status(from_numbers, to_numbers)

                if iqbal_gate_state == 'OPEN':
                    iqbal_gate_color = 'green'
                    iqbal_symbol = '🟢'
                elif iqbal_gate_state == 'CLOSED':
                    iqbal_gate_color = 'red'
                    iqbal_symbol = '🔴'
                if kushal_gate_state == 'OPEN':
                    kushal_gate_color = 'green'
                    kushal_symbol = '🟢'
                elif kushal_gate_state == 'CLOSED':
                    kushal_gate_color = 'red'
                    kushal_symbol = '🔴'

                if kottikulam_gate_state == 'OPEN':
                    kottikulam_gate_color = 'green'
                    kottikulam_symbol = '🟢'
                else:
                    kottikulam_gate_color = 'red'
                    kottikulam_symbol = '🔴'

                unknown = False
                # newly added feb 14
                for row in table._rows:
                    text = 'We dont have any info of this train, spot this train and identify gate status yourself.'
                    if text in row[5]:
                        unknown = True
                        break
                    #Log.d("Row", str(row))

                result_output = f"""
                <html>
                <body>
                Gate Status: <font color='{kottikulam_gate_color}'>Kottikulam Gate is {kottikulam_gate_state} {kottikulam_symbol}</font><br>
                Reason:      <font color='{kottikulam_gate_color}'>{kottikulam_gate_msg}</font><br>
                Status as of:      <font color='{kottikulam_gate_color}'>{kottikulam_status_as_of}</font><br>
                
                <font color='gray'></font><br>

                Gate Status: <font color='{iqbal_gate_color}'>Iqbal Gate is {iqbal_gate_state} {iqbal_symbol}</font><br>
                Reason:      <font color='{iqbal_gate_color}'>{iqbal_gate_msg}</font><br>
                Status as of:      <font color='{iqbal_gate_color}'>{iqbal_status_as_of}</font><br>
                
                <font color='gray'></font><br>

                Gate Status: <font color='{kushal_gate_color}'>Kushalnagar Gate is {kushal_gate_state} {kushal_symbol}</font><br>
                Reason: <font color='{kushal_gate_color}'>{kushal_gate_msg}</font><br>
                Status as of:      <font color='{kushal_gate_color}'>{kushal_status_as_of}</font><br>
                
                <font color='gray'></font><br>
                <font color='gray'></font><br>
                
                More Details for your plan:<br>
                {f"Note:    <font color='red'>There is at least one train with unknown info. Spot it and identify the gate status yourself.</font><br>" if unknown else ""}
                <font color='blue'>This does not account for goods trains and maintenance schedules.</font>
                <font color='gray'></font><br>

                </body>
                </html>
                """

                table.max_width['Number'] = 12
                table.max_width['Name'] = 40
                table.max_width['Location'] = 30
                table.max_width['Upcoming'] = 30
                table.max_width['Time to US(m)'] = 5
                table.max_width['Reason Info'] = 80

                table.field_names = ['Number', 'Name', 'Location', 'Upcoming', 'Time to US(m)', 'Reason Info']

                # Get the table string and format it for Kivy Label
                table.align = "l"
                # print(table)
                table_string = table.get_string()
                table_text = f"\n\n{table_string}"
                output_capture.write(result_output)

                table_data_dict = [dict(zip(table.field_names, row)) for row in table.rows]
                column_names_dict = {field: field for field in table.field_names}
                table_data_dict.insert(0, column_names_dict)
                # Convert the list of dictionaries to a JSON string
                table_data_json = json.dumps(table_data_dict, indent=4)

                output_capture.write(table_data_json)

            else:
                global filtered_train_numbers_to_java
                filtered_train_numbers_to_java = []
                # print(f"Gate Status:    Iqbal Gate is OPEN")
                # print(f"Gate Status:    KushalNagar Gate is OPEN")
                # print(f"No train for at least 20 minutes")
                """
                if iqbal_gate_state == 'OPEN':
                    iqbal_gate_color = 'green'
                    iqbal_symbol = '🟢'
                elif iqbal_gate_state == 'CLOSED':
                    iqbal_gate_color = 'red'
                    iqbal_symbol = '🔴'
                if kushal_gate_state == 'OPEN':
                    kushal_gate_color = 'green'
                    kushal_symbol = '🟢'
                elif kushal_gate_state == 'CLOSED':
                    kushal_gate_color = 'red'
                    kushal_symbol = '🔴'"""

                iqbal_gate_color = 'green'
                iqbal_symbol = '🟢'
                kushal_gate_color = 'green'
                kushal_symbol = '🟢'
                kottikulam_gate_color = 'green'
                kottikulam_symbol = '🟢'

                result_output = f"""
<html>
<body>
Gate Status: <font color='{kottikulam_gate_color}'>Kottikulam Gate is OPEN {kottikulam_symbol}</font><br>
Gate Status: <font color='{iqbal_gate_color}'>Iqbal Gate is OPEN {iqbal_symbol}</font><br>
Gate Status: <font color='{kushal_gate_color}'>Kushalnagar Gate is OPEN {kushal_symbol}</font><br>
Reason: <font color='green'>No train for at least 25 minutes</font><br>
Status as of (kottikulam):      <font color='{kottikulam_gate_color}'></font><br>
Status as of (iqbal):      <font color='{iqbal_gate_color}'></font><br>
Status as of (kushal):      <font color='{kushal_gate_color}'></font><br>

<font color='gray'></font><br>
<font color='gray'></font><br>

More Details for your plan:<br>
<font color='blue'>This does not account for goods trains and maintenance schedules.</font>
<font color='gray'></font><br>

</body>
</html>
"""

                output_capture.write(result_output)

        main()

    global filtered_train_numbers_to_java

    AppFunction()
    sys.stdout = sys.__stdout__  # reset

    #filtered_train_numbers_to_java = ['16337', '20910', '16651', '16511', '16512', '16630', '56718', '16585']
    # Return the list to Java
    return list(set(filtered_train_numbers_to_java))
