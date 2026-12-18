from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import csv
import os
import time
import PySimpleGUI as sg
import matplotlib

matplotlib.use('TkAgg')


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


def match_at_reccursive(text, pattern, i, j=0):
    """Recursive helper function to check if pattern matches text starting at index i."""
    if j == len(pattern):
        return True
    if i >= len(text) or text[i] != pattern[j]:
        return False
    return match_at_reccursive(text, pattern, i + 1, j + 1)


def naive_search_reccursive(text, pattern, i=0, occurrences=None):
    """Recursive naive search to find all occurrences of a pattern in a given text O (n*m)."""
    if occurrences is None:
        occurrences = []
    n = len(text)
    m = len(pattern)

    if m == 0 or m > n or i > n-m:
        return occurrences

    if match_at_reccursive(text, pattern, i):
        occurrences.append(i)
    return naive_search_reccursive(text, pattern, i + 1, occurrences)


def run_search(data_subset, target_indices, header, pattern, search_func):
    """Runs the search function on the specified data subset and returns the results."""
    start_time = time.perf_counter()
    total_matches = 0
    match_summary = []
    csv_export_rows = []
    search_pattern = pattern.lower()

    for row_index, row in enumerate(data_subset):
        for col_index in target_indices:
            if col_index < len(row):
                cell_text = str(row[col_index])
                indices = search_func(cell_text.lower(), search_pattern)
                if indices:
                    total_matches += len(indices)
                    col_name = (
                        header[col_index]
                        if col_index < len(header)
                        else f'Col {col_index + 1}'
                    )
                    match_summary.append(
                        f"Row {row_index + 1} [{col_name}]: '{cell_text}' (index {indices})"
                    )
                    csv_export_rows.append(
                        [row_index + 1, col_name,
                            cell_text, str(indices)] + row
                    )

    elapsed_time_ms = (time.perf_counter() - start_time) * 1000
    return elapsed_time_ms, total_matches, match_summary, csv_export_rows


def build_benchmark_table_rows(benchmark_results):
    """Builds sorted rows for the Iterative vs Recursive comparison table."""
    rows = []
    for size in sorted(benchmark_results.keys()):
        entry = benchmark_results[size]
        iter_time = entry['iteratif']
        recur_time = entry['rekursif']
        iter_str = f"{iter_time:.4f} ms" if iter_time is not None else "N/A"
        recur_str = f"{recur_time:.4f} ms" if recur_time is not None else "N/A"
        diff_str = (
            f"{(recur_time - iter_time):+.4f} ms"
            if iter_time is not None and recur_time is not None
            else "N/A"
        )
        rows.append([size, iter_str, recur_str, diff_str,
                    entry['matches'], entry['pattern']])
    return rows


def draw_figure(canvas, figure):
    """Draws a matplotlib figure onto a Tkinter canvas."""
    figure_canvas_agg = FigureCanvasTkAgg(figure, canvas)
    figure_canvas_agg.draw()
    figure_canvas_agg.get_tk_widget().pack(side='top', fill='both', expand=1)
    return figure_canvas_agg


def update_benchmark_chart(figure, canvas_agg, benchmark_results):
    """Updates the benchmark chart with new results."""
    figure.clear()
    ax = figure.add_subplot(111)

    sizes = sorted(benchmark_results.keys())
    iter_sizes = [
        i_size for i_size in sizes if benchmark_results[i_size]['iteratif'] is not None]
    iter_times = [benchmark_results[i_size]['iteratif']
                  for i_size in iter_sizes]
    recur_sizes = [
        r_size for r_size in sizes if benchmark_results[r_size]['rekursif'] is not None]
    recur_times = [benchmark_results[r_size]['rekursif']
                   for r_size in recur_sizes]

    if iter_sizes:
        ax.plot(iter_sizes, iter_times, marker='o', label='Iterative')
    if recur_sizes:
        ax.plot(recur_sizes, recur_times, marker='o',
                linestyle='--', label='Recursive')

    ax.set_xlabel('Input Size (Number of Rows)')
    ax.set_ylabel('Execution Time (ms)')
    ax.set_title('Iterative vs Recursive Search Performance')
    ax.grid(True, linestyle=':', alpha=0.7)

    if iter_sizes or recur_sizes:
        ax.legend()
    else:
        ax.text(
            0.5,
            0.5,
            'Belum ada data perbandingan.\nJalankan Search pada beberapa Input Size.',
            ha='center',
            va='center',
            transform=ax.transAxes,
        )

    figure.tight_layout()
    canvas_agg.draw()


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
                values=[], enable_events=True, size=(40, 18), key='-FILE LIST-'
            )
        ],
        [sg.Text('Target Medical Column:')],
        [
            sg.Combo(
                [
                    'All Medical Columns',
                    'Medical Condition',
                    'Medication',
                    'Test Results',
                ],
                default_value='All Medical Columns',
                key='-TARGET-COL-',
                readonly=True,
                size=(32, 1),
            )
        ],
        [sg.Text('Input Size (jumlah baris):')],
        [
            sg.InputText(key='-INPUT-SIZE-', size=(14, 1)),
            sg.Text('/ 0 rows', key='-MAX-ROWS-'),
        ],
        [sg.Text('Metode Algoritma:')],
        [
            sg.Radio('Iteratif', 'METHOD', key='-M-ITER-', default=True),
            sg.Radio('Rekursif', 'METHOD', key='-M-REC-'),
            sg.Radio('Keduanya', 'METHOD', key='-M-BOTH-'),
        ],
        [sg.Text('Search Pattern (O(n * m)):')],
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
        [sg.Multiline(size=(50, 8), key='-SEARCH-RESULT-', disabled=True)],
    ]

    tab_benchmark_layout = [
        [
            sg.Text(
                'Tabel Perbandingan Running Time (Iteratif vs Rekursif)',
                font=('Helvetica', 10, 'bold'),
            )
        ],
        [
            sg.Table(
                values=[],
                headings=[
                    'Input Size',
                    'Iteratif (ms)',
                    'Rekursif (ms)',
                    'Selisih (Rec-It)',
                    'Matches',
                    'Pattern',
                ],
                auto_size_columns=False,
                col_widths=[10, 12, 12, 14, 9, 12],
                justification='center',
                num_rows=6,
                key='-BENCHMARK-TABLE-',
                expand_x=True,
            )
        ],
        [sg.Button('Clear Table'), sg.Button('Save Chart (PNG)')],
        [sg.Canvas(key='-CANVAS-', size=(560, 320),
                   expand_x=True, expand_y=True)],
    ]

    right_tabs = [
        [
            sg.TabGroup(
                [
                    [
                        sg.Tab('Data & Search Result', csv_table),
                        sg.Tab('Perbandingan & Grafik', tab_benchmark_layout),
                    ]
                ],
                expand_x=True,
                expand_y=True,
            )
        ]
    ]

    layout = [
        [
            sg.Column(file_list_column, vertical_alignment='top'),
            sg.VSeperator(),
            sg.Column(right_tabs, expand_x=True, expand_y=True),
        ],
        [sg.Button('Exit')],
    ]

    window = sg.Window(
        'CSV Viewer & Naive Search (Iteratif vs Rekursif)',
        layout,
        resizable=True,
        finalize=True,
        size=(980, 680),
    )
    window.set_min_size((980, 680))

    figure = Figure(figsize=(6, 3.2), dpi=100)
    canvas_agg = draw_figure(window['-CANVAS-'].TKCanvas, figure)

    return window, figure, canvas_agg


# Initialize window and state variables
window, figure, canvas_agg = create_window()
current_csv_data = []
current_folder = ''
header = []
benchmark_results = {}
update_benchmark_chart(figure, canvas_agg, benchmark_results)

while True:
    event, values = window.read()

    if event == 'Exit' or event == sg.WIN_CLOSED:
        break

    # Folder name was filled in, make a list of files in the folder
    if event == '-FOLDER-':
        current_folder = values['-FOLDER-']
        try:
            file_list = os.listdir(current_folder)
        except Exception:
            file_list = []

        fnames = [
            f
            for f in file_list
            if os.path.isfile(os.path.join(current_folder, f))
            and f.lower().endswith('.csv')
        ]
        window['-FILE LIST-'].update(fnames)

    elif event == '-FILE LIST-':  # A file was chosen from the listbox
        if not values['-FILE LIST-']:
            continue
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

            # Save current ui state before recreating window layout
            folder_val = current_folder
            file_items = window['-FILE LIST-'].get_list_values()
            pattern_val = values.get('-PATTERN-', '')
            target_col_val = values.get('-TARGET-COL-', 'All Medical Columns')
            m_iter = values.get('-M-ITER-', True)
            m_rec = values.get('-M-REC-', False)
            m_both = values.get('-M-BOTH-', False)

            benchmark_results = {}  # reset benchmark results upon dataset change

            window.close()

            # Re-create window with column headers & data
            window, figure, canvas_agg = create_window(
                header=header, data=current_csv_data, filename_str=selected_file
            )

            # Restore UI states
            window['-FOLDER-'].update(folder_val)
            window['-FILE LIST-'].update(file_items)
            window['-PATTERN-'].update(pattern_val)
            window['-TARGET-COL-'].update(target_col_val)
            window['-INPUT-SIZE-'].update(str(len(current_csv_data)))
            window['-MAX-ROWS-'].update(f'/ {len(current_csv_data)} rows')
            window['-M-ITER-'].update(m_iter)
            window['-M-REC-'].update(m_rec)
            window['-M-BOTH-'].update(m_both)
            window['-BENCHMARK-TABLE-'].update([])
            update_benchmark_chart(figure, canvas_agg, benchmark_results)
            window['-SEARCH-RESULT-'].update(
                f'Loaded {len(current_csv_data)} rows and {len(header)} columns successfully.'
            )

        except Exception as e:
            window['-TOUT-'].update(f'Error loading file: {e}')

    elif event == 'Clear Table':
        benchmark_results.clear()
        window['-BENCHMARK-TABLE-'].update([])
        update_benchmark_chart(figure, canvas_agg, benchmark_results)
        window['-SEARCH-RESULT-'].update('Benchmark table cleared.')

    elif event == 'Save Chart (PNG)':
        save_dir = current_folder if os.path.isdir(
            current_folder) else os.getcwd()
        output_png_path = os.path.join(save_dir, 'benchmark_chart.png')
        try:
            figure.savefig(output_png_path)
            window['-SEARCH-RESULT-'].update(
                f'Benchmark chart saved to: {output_png_path}')
            sg.popup_quick_message(
                f'Chart saved to:\n{output_png_path}', auto_close_duration=3
            )
        except Exception as e:
            window['-SEARCH-RESULT-'].update(
                f'Failed to save benchmark chart: {e}')
            sg.popup_error(f'Failed to save chart: {e}')

    elif event == 'Search':
        pattern = values.get('-PATTERN-', '')
        if not pattern:
            window['-SEARCH-RESULT-'].update('Please enter a search pattern.')
            continue

        if not current_csv_data:
            window['-SEARCH-RESULT-'].update('No CSV data loaded to search.')
            continue

        # validate input size
        total_rows = len(current_csv_data)
        raw_size = values.get('-INPUT-SIZE-', '').strip()
        if not raw_size:
            input_size = total_rows
            window['-INPUT-SIZE-'].update(str(input_size))
        else:
            try:
                input_size = int(raw_size)
                if input_size < 1 or input_size > total_rows:
                    raise ValueError
            except ValueError:
                window['-SEARCH-RESULT-'].update(
                    f'Invalid Input Size. Must be an integer between 1 and {total_rows}.'
                )
                continue

        data_subset = current_csv_data[:input_size]

        # Batasi pencarian hanya pada kolom medis yang dipilih
        selected_filter = values.get('-TARGET-COL-', 'All Medical Columns')
        if selected_filter == 'All Medical Columns':
            target_columns = {'Medical Condition',
                              'Medication', 'Test Results'}
        else:
            target_columns = {selected_filter}

        target_indices = [
            idx for idx, col in enumerate(header) if col.strip() in target_columns
        ]

        # Fallback ke semua kolom jika dataset tidak memiliki header medis tersebut
        if not target_indices:
            target_indices = list(range(len(header)))

        # check search method selection
        run_iterative = values.get(
            '-M-ITER-', False) or values.get('-M-BOTH-', False)
        run_recursive = values.get(
            '-M-REC-', False) or values.get('-M-BOTH-', False)

        # intialize or reset benchmar row if pattern or filter changes
        existing_benchmark_entry = benchmark_results.get(input_size)
        if ((not existing_benchmark_entry)
            or (existing_benchmark_entry['pattern'].lower() != pattern.lower())
                or (existing_benchmark_entry['filter'] != selected_filter)):
            benchmark_results[input_size] = {
                'iteratif': None,
                'rekursif': None,
                'matches': 0,
                'pattern': pattern,
                'filter': selected_filter
            }

        time_lines = []
        total_matches = 0
        match_summary = []
        csv_export_rows = []

        if run_iterative:
            elapsed_iter, matches_iter, summary_iter, csv_rows_iter = run_search(
                data_subset, target_indices, header, pattern, naive_search
            )
            benchmark_results[input_size]['iteratif'] = elapsed_iter
            benchmark_results[input_size]['matches'] = matches_iter
            total_matches = matches_iter
            match_summary = summary_iter
            csv_export_rows = csv_rows_iter
            time_lines.append(f'Iterative: {elapsed_iter:.4f} ms')

        if run_recursive:
            elapsed_recur, matches_recur, summary_recur, csv_rows_recur = run_search(
                data_subset, target_indices, header, pattern, naive_search_reccursive
            )
            benchmark_results[input_size]['rekursif'] = elapsed_recur
            benchmark_results[input_size]['matches'] = matches_recur
            time_lines.append(f'Recursive: {elapsed_recur:.4f} ms')
            if not run_iterative:
                total_matches = matches_recur
                match_summary = summary_recur
                csv_export_rows = csv_rows_recur

        # Update comparison table & chart
        window['-BENCHMARK-TABLE-'].update(
            build_benchmark_table_rows(benchmark_results)
        )
        update_benchmark_chart(figure, canvas_agg, benchmark_results)

        # Simpan hasil pencarian ke file CSV (mode 'w' otomatis overwrite jika sudah ada)
        save_dir = current_folder if os.path.isdir(
            current_folder) else os.getcwd()
        output_csv_path = os.path.join(save_dir, 'search_results.csv')

        try:
            with open(output_csv_path, mode='w', newline='', encoding='utf-8') as out_file:
                writer = csv.writer(out_file)
                writer.writerow(
                    ['Row', 'Matched Column', 'Matched Value',
                        'Match Indices'] + header
                )
                writer.writerows(csv_export_rows)
            save_status = f'Saved (overwritten) to: {output_csv_path}'
        except Exception as e:
            save_status = f'Failed to save CSV: {e}'

        timing_summary = ' | '.join(time_lines)
        if total_matches == 0:
            output_str = (
                f"No occurrences of '{pattern}' in first {input_size} rows ({timing_summary}).\n"
                f'{save_status}'
            )
        else:
            output_str = (
                f"Found {total_matches} occurrences of '{pattern}' in first {input_size} rows.\n"
                f'{timing_summary}\n'
                f'{save_status}\n'
                + '\n'.join(match_summary[:20])
            )

        window['-SEARCH-RESULT-'].update(output_str)

window.close()
