import csv
from curses import window
import os
import time
import PySimpleGUI as sg


def naive_search(text, pattern):
    """Performs O (n * m) naive search algorithm to find all occurrences of a pattern in a given text."""
    occurrences = []
    n = len(text)
    m = len(pattern)

    if m == 0 or m > n:
        return occurrences

    for i in range(n - m + 1):
        match = True
        for j in range(m):
            if text[i + j] != pattern[j]:
                match = False
                break
        if match:
            occurrences.append(i)
    return occurrences


def create_window(header=None, data=None, filename_str=''):
    if header is None:
        header = ['Col 1', 'Col 2', 'Col 3']
    if data is None:
        data = [['(No file selected)', '', '']]

    file_list_column = [
        [
            sg.Text('CSV Folder'),
            sg.In(size=(25, 1), enable_events=True, key='-FOLDER-'),
            sg.FolderBrowse(),
        ],
        [
            sg.Listbox(
                values=[], enable_events=True, size=(40, 20), key='-FILE LIST-'
            )
        ],
        [sg.Text('Search Pattern (O (n * m) complexity):')],
        [sg.InputText(key='-PATTERN-', size=(22, 1)), sg.Button('Search')],
    ]

    csv_table = [
        [
            sg.Text(
                f'Loaded: {filename_str}'
                if filename_str
                else 'Choose a CSV file from list on left:',
                key='-TOUT-',
                size=(40, 2),
            )
        ],
        [
            sg.Table(
                values=data,
                headings=header,
                max_col_width=30,
                auto_size_columns=True,
                col_widths=[15] * len(header),
                justification='left',
                num_rows=15,
                key='-CSV-TABLE-',
                enable_events=True,
                expand_x=True,
                expand_y=True,
            )
        ],
        [sg.Text('Search Result:', font=('Helvetica', 10, 'bold'))],
        [sg.Multiline(size=(40, 5), key='-SEARCH-RESULT-', disabled=True)],
    ]

    layout = [
        [
            sg.Column(file_list_column),
            sg.VSeperator(),
            sg.Column(csv_table, expand_x=True, expand_y=True),
        ],
        [sg.Button('Exit')],
    ]

    window = sg.Window(
        'CSV Viewer & Naive Search',
        layout,
        resizable=True,
        finalize=True,
        size=(850, 600),
    )
    window.set_min_size((850, 600))
    return window


# Initialize window and state variables
window = create_window()
current_csv_data = []
current_folder = ''

while True:
    event, values = window.read()

    if event == 'Exit' or event == sg.WIN_CLOSED:
        break

    # Folder name was filled in, make a list of files in the folder
    if event == '-FOLDER-':
        current_folder = values['-FOLDER-']
        try:
            file_list = os.listdir(current_folder)
        except:
            file_list = []

        fnames = [
            f
            for f in file_list
            if os.path.isfile(os.path.join(current_folder, f))
            and f.lower().endswith(('.csv'))
        ]
        window['-FILE LIST-'].update(fnames)

    elif event == '-FILE LIST-':  # A file was chosen from the listbox
        try:
            selected_file = values['-FILE LIST-'][0]
            filename = os.path.join(current_folder, selected_file)

            # Read CSV file and extract headers and rows
            header = []
            current_csv_data = []
            with open(filename, 'r', encoding='utf-8', errors='ignore') as f:
                reader = csv.reader(f)
                header = next(reader, [])
                current_csv_data = list(reader)

            # Save current user inputs before recreating window layout
            folder_val = current_folder
            file_items = window['-FILE LIST-'].get_list_values()
            pattern_val = values.get('-PATTERN-', '')

            window.close()

            # Re-create window with 15+ column headers & data
            window = create_window(
                header=header, data=current_csv_data, filename_str=selected_file
            )

            # Restore UI states
            window['-FOLDER-'].update(folder_val)
            window['-FILE LIST-'].update(file_items)
            window['-PATTERN-'].update(pattern_val)
            window['-SEARCH-RESULT-'].update(
                f'Loaded {len(current_csv_data)} rows and {len(header)} columns successfully.'
            )

        except Exception as e:
            window['-TOUT-'].update(f'Error loading file: {e}')

    elif event == 'Search':
        pattern = values.get('-PATTERN-', '')
        if not pattern:
            window['-SEARCH-RESULT-'].update('Please enter a search pattern.')
            continue

        if not current_csv_data:
            window['-SEARCH-RESULT-'].update('No CSV data loaded to search.')
            continue

        # Start timing the search execution
        start_time = time.perf_counter()

        total_matches = 0
        match_summary = []

        for row_index, row in enumerate(current_csv_data):
            row_text = ','.join(str(cell) for cell in row)
            indices = naive_search(row_text, pattern)
            if indices:
                total_matches += len(indices)
                match_summary.append(
                    f'Row {row_index + 1}: Found at indices {indices}')

        # Stop timing
        end_time = time.perf_counter()
        elapsed_time_ms = (end_time - start_time) * \
            1000  # Convert to milliseconds

        if total_matches == 0:
            output_str = (
                f"No occurrences of '{pattern}' found in the CSV data.\n"
                f'Search Time: {elapsed_time_ms:.4f} ms'
            )
        else:
            output_str = (
                f"Found {total_matches} occurrences of '{pattern}' in {elapsed_time_ms:.4f} ms.\n"
                + '\n'.join(match_summary[:10])
            )

        window['-SEARCH-RESULT-'].update(output_str)

window.close()
