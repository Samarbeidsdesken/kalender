"""
    Convert a CSV file in the format of the sample Google Sheet into usable Timeline JSON.
    Currently inflexible about time formats: if "Time" or "End Time" are included, values must
    be in 24-hour time and must include hours, minutes, and seconds. Milliseconds are not 
    supported. Adjust the time format string in populate time if necessary.
"""
import json, csv
import sys
from datetime import datetime

HEADERS = [
'Year',
'Month',
'Day',
'Time',
'End Year',
'End Month',
'End Day',
'End Time',
'Display Date',
'Headline',
'Text',
'Media',
'Media Credit',
'Media Caption',
'Media Thumbnail',
'Type',
'Group',
'Background',
]

def populate_time(time_str, target_dict):
    try:
        parsed = datetime.strptime(time_str, '%H:%M:%S')
        target_dict['hour'] = parsed.hour
        target_dict['minute'] = parsed.minute
        target_dict['second'] = parsed.second
    except ValueError:
        print(f"Invalid time string: {time_str}; must use %H:%M:%S format")

def main(csv_filename, json_filename=None):
    print(f"Leser data fra {csv_filename}")
    out = {
        'events': []
    }
    
    # Norske måneder for å bygge den pene dato-strengen
    norske_maaneder = ["", "januar", "februar", "mars", "april", "mai", "juni", "juli", "august", "september", "oktober", "november", "desember"]

    with open(csv_filename, encoding='utf-8-sig') as f:
        r = csv.DictReader(f)
        for csv_row in r:
            json_row = {
                'media': {},
                'start_date': {},
                'text': {}
            }
            json_row['media']['url'] = csv_row['Media']
            json_row['media']['credit'] = csv_row['Media Credit']
            json_row['media']['caption'] = csv_row['Media Caption']
            json_row['media']['thumbnail'] = csv_row['Media Thumbnail']

            json_row['text']['headline'] = csv_row['Headline']
            json_row['text']['text'] = csv_row['Text']

            # --- START DATO ---
            if csv_row['Year']: json_row['start_date']['year'] = csv_row['Year']
            if csv_row['Month']: json_row['start_date']['month'] = csv_row['Month']
            if csv_row['Day']: json_row['start_date']['day'] = csv_row['Day']
            
            if csv_row['Time']:
                populate_time(csv_row['Time'], json_row['start_date'])

            # Fanger opp manuelt satt Display Date fra regnearket
            if csv_row.get('Display Date'):
                json_row['display_date'] = csv_row['Display Date']

            # --- SLUTT DATO ---
            if csv_row['End Year'] or csv_row['End Time']:
                json_row['end_date'] = {}
                if csv_row['End Year']: json_row['end_date']['year'] = csv_row['End Year']
                if csv_row['End Month']: json_row['end_date']['month'] = csv_row['End Month']
                if csv_row['End Day']: json_row['end_date']['day'] = csv_row['End Day']
                
                if csv_row['End Time']:
                    populate_time(csv_row['End Time'], json_row['end_date'])

            # --- LOGIKK: Skreddersydd visning av dato/tid ---
            har_start_dato = bool(csv_row['Year'] and csv_row['Month'] and csv_row['Day'])
            har_slutt_dato = bool(csv_row['End Year'] and csv_row['End Month'] and csv_row['End Day'])
            
            # Bare overstyr hvis regnearket IKKE allerede har fylt inn "Display Date" manuelt
            if har_start_dato and not csv_row.get('Display Date'):
                try:
                    start_mnd = norske_maaneder[int(csv_row['Month'])]
                except (ValueError, IndexError):
                    start_mnd = csv_row['Month']

                start_tid = f" kl. {':'.join(csv_row['Time'].split(':')[:2])}" if csv_row['Time'] else ""

                if har_slutt_dato:
                    try:
                        slutt_mnd = norske_maaneder[int(csv_row['End Month'])]
                    except (ValueError, IndexError):
                        slutt_mnd = csv_row['End Month']
                        
                    slutt_tid = f" kl. {':'.join(csv_row['End Time'].split(':')[:2])}" if csv_row['End Time'] else ""

                    samme_dato = (csv_row['Year'] == csv_row['End Year'] and 
                                  csv_row['Month'] == csv_row['End Month'] and 
                                  csv_row['Day'] == csv_row['End Day'])

                    if samme_dato:
                        if csv_row['Time'] and csv_row['End Time'] and csv_row['Time'] != csv_row['End Time']:
                            slutt_tid_ren = ":".join(csv_row['End Time'].split(":")[:2])
                            json_row['display_date'] = f"{csv_row['Day']}. {start_mnd} {csv_row['Year']}{start_tid} - {slutt_tid_ren}"
                            
                            if 'end_date' in json_row:
                                del json_row['end_date']
                    else:
                        start_str = f"{csv_row['Day']}. {start_mnd} {csv_row['Year']}{start_tid}"
                        slutt_str = f"{csv_row['End Day']}. {slutt_mnd} {csv_row['End Year']}{slutt_tid}"
                        
                        json_row['display_date'] = f"{start_str} - {slutt_str}"
                
                # --- NY LOGIKK: Bare startdato, med tidspunkt ---
                elif csv_row['Time']:
                    json_row['display_date'] = f"{csv_row['Day']}. {start_mnd} {csv_row['Year']}{start_tid}"

            # type, group, background
            json_row['group'] = csv_row['Group']
            if csv_row['Background']:
                if csv_row['Background'].startswith('http'):
                    json_row['background'] = {'url': csv_row['Background']}
                else:
                    json_row['background'] = {'color': csv_row['Background']}
                    
            if csv_row['Type'] == 'title':
                out['title'] = json_row
            elif csv_row['Type'] == 'era':
                out.get('eras',[]).append(json_row)
            else:
                out['events'].append(json_row)
            
    if json_filename:
        with open(json_filename, 'w', encoding="utf-8") as f_out:
            json.dump(out, f_out, indent=2, ensure_ascii=False)
    else:
        json.dump(out, sys.stdout, indent=2, ensure_ascii=False)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(f"Usage: {sys.argv[0]} input_filename.csv [output_filename.json]\nIf output_filename is not specified, will dump to standard out") 
    main(*sys.argv[1:])