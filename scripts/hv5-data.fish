#!/usr/bin/env fish
# HYPERVERSAL V — one-command global data fetcher and verifier.
# Requires fish 3.4+ and Python 3.10+. No third-party Python packages are needed.

set -l SCRIPT_DIR (path dirname (status filename))
set -l ROOT (path resolve "$SCRIPT_DIR/..")
set -l VENV "$ROOT/.venv"
set -l PYTHON "$VENV/bin/python"
set -l CLI "$VENV/bin/hv5-data"

function usage
    echo "HYPERVERSAL V — global data fetch + verification"
    echo ""
    echo "Usage:"
    echo "  scripts/hv5-data.fish setup"
    echo "  scripts/hv5-data.fish wizard"
    echo "  scripts/hv5-data.fish countries [--region REGION]"
    echo "  scripts/hv5-data.fish fetch --indicator CODE [--countries all|POL,DEU] [--region REGION] --from-year YEAR --to-year YEAR --output FILE"
    echo "  scripts/hv5-data.fish verify REPORT.json"
    echo "  scripts/hv5-data.fish run <same arguments as fetch>  # fetch, then verify"
    echo ""
    echo "Examples:"
    echo "  scripts/hv5-data.fish wizard"
    echo "  scripts/hv5-data.fish run --indicator SP.POP.TOTL --countries all --from-year 2020 --to-year 2025 --output research/data/world-population.json"
    echo "  scripts/hv5-data.fish run --indicator NY.GDP.MKTP.CD --region 'Europe & Central Asia' --from-year 2010 --to-year 2025 --output research/data/europe-gdp.json"
end

function ensure_cli --argument-names root venv cli
    if not command -q python3
        echo "ERROR: Python 3 is required." >&2
        return 2
    end
    if not test -x "$venv/bin/python"
        echo "Creating virtual environment..."
        python3 -m venv "$venv"
        or return $status
    end
    if not test -x "$cli"
        echo "Installing HYPERVERSAL V from this repository..."
        "$venv/bin/python" -m pip install --no-input -e "$root"
        or return $status
    end
end

if test (count $args) -eq 0
    usage
    exit 0
end

set -l action $argv[1]
set -l args $argv[2..-1]

switch $action
    case help -h --help
        usage
        exit 0

    case setup
        ensure_cli "$ROOT" "$VENV" "$CLI"
        or exit $status
        echo "Ready. Try: scripts/hv5-data.fish wizard"
        exit 0

    case countries
        ensure_cli "$ROOT" "$VENV" "$CLI"
        or exit $status
        "$CLI" countries $args
        exit $status

    case verify
        if test (count $args) -ne 1
            echo "Usage: scripts/hv5-data.fish verify REPORT.json" >&2
            exit 2
        end
        ensure_cli "$ROOT" "$VENV" "$CLI"
        or exit $status
        "$CLI" verify "$args[1]"
        exit $status

    case fetch
        ensure_cli "$ROOT" "$VENV" "$CLI"
        or exit $status
        "$CLI" fetch $args
        exit $status

    case run
        ensure_cli "$ROOT" "$VENV" "$CLI"
        or exit $status
        set -l output ""
        for i in (seq (count $args))
            if test "$args[$i]" = "--output"
                set -l next (math $i + 1)
                if test $next -le (count $args)
                    set output "$args[$next]"
                end
            end
        end
        if test -z "$output"
            echo "ERROR: run requires --output FILE" >&2
            exit 2
        end
        "$CLI" fetch $args
        or exit $status
        echo ""
        echo "Verifying saved report and original source response..."
        "$CLI" verify "$output"
        exit $status

    case wizard
        ensure_cli "$ROOT" "$VENV" "$CLI"
        or exit $status

        echo "=== HYPERVERSAL V / Global data wizard ==="
        echo "Provider: World Bank Open Data"
        echo "Select geography:"
        echo "  1) All countries and available aggregates"
        echo "  2) One region"
        echo "  3) Selected countries (ISO-3 codes)"
        read -P "Choice [1]: " scope
        if test -z "$scope"
            set scope 1
        end

        set -l geography_args
        switch $scope
            case 2
                read -P "Region name or World Bank region code (e.g. Europe & Central Asia): " region
                if test -z "$region"
                    echo "A region is required." >&2
                    exit 2
                end
                set geography_args --region "$region"
            case 3
                read -P "ISO-3 codes, comma-separated (e.g. POL,DEU,JPN): " codes
                if test -z "$codes"
                    echo "At least one country code is required." >&2
                    exit 2
                end
                set geography_args --countries "$codes"
            case '*'
                set geography_args --countries all
        end

        read -P "Indicator code [SP.POP.TOTL]: " indicator
        if test -z "$indicator"
            set indicator SP.POP.TOTL
        end
        set -l current_year (date +%Y)
        read -P "First year [2000]: " from_year
        if test -z "$from_year"
            set from_year 2000
        end
        read -P "Last year [$current_year]: " to_year
        if test -z "$to_year"
            set to_year "$current_year"
        end
        read -P "Output report [research/data/global-data.json]: " output
        if test -z "$output"
            set output research/data/global-data.json
        end

        "$CLI" fetch --indicator "$indicator" $geography_args --from-year "$from_year" --to-year "$to_year" --output "$output"
        or exit $status
        echo ""
        echo "=== Automatic verification ==="
        "$CLI" verify "$output"
        exit $status

    case '*'
        echo "Unknown command: $action" >&2
        usage
        exit 2
end
