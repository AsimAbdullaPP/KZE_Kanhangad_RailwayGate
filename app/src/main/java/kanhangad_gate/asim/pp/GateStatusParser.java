package kanhangad_gate.asim.pp;

import android.text.Html;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.List;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public final class GateStatusParser {
    private static final Pattern KOTTIKULAM_STATUS_PATTERN =
            Pattern.compile("Kot+ik+ulam\\s+Gate\\s+is\\s+(OPEN|CLOSED)", Pattern.CASE_INSENSITIVE);
    private static final Pattern IQBAL_STATUS_PATTERN =
            Pattern.compile("Iqbal\\s+Gate\\s+is\\s+(OPEN|CLOSED)", Pattern.CASE_INSENSITIVE);
    private static final Pattern KUSHAL_STATUS_PATTERN =
            Pattern.compile("Kushalnagar\\s+Gate\\s+is\\s+(OPEN|CLOSED)", Pattern.CASE_INSENSITIVE);
    private static final Pattern REASON_PATTERN =
            Pattern.compile("^Reason:\\s*(.*)$", Pattern.CASE_INSENSITIVE);
    private static final Pattern STATUS_AS_OF_PATTERN =
            Pattern.compile("^Status\\s+as\\s+of(?:\\s*\\((iqbal|kushal|kottikulam|kotikulam)\\))?:\\s*(.*)$", Pattern.CASE_INSENSITIVE);

    private GateStatusParser() {
    }

    public static final class GatePrediction {
        public final boolean isOpen;
        public final String reason;
        public final String statusAsOf;

        public GatePrediction(boolean isOpen, String reason, String statusAsOf) {
            this.isOpen = isOpen;
            this.reason = reason == null ? "" : reason.trim();
            this.statusAsOf = statusAsOf == null ? "" : statusAsOf.trim();
        }
    }

    public static final class ParsedStatus {
        public final boolean parsedSuccessfully;
        public final GatePrediction kottikulam;
        public final GatePrediction iqbal;
        public final GatePrediction kushalnagar;
        public final boolean hasUnknownTrain;
        public final boolean noTrainsWindow;
        public final String disclaimer;
        public final String fallbackText;

        public ParsedStatus(
                boolean parsedSuccessfully,
                GatePrediction iqbal,
                GatePrediction kushalnagar,
                boolean hasUnknownTrain,
                boolean noTrainsWindow,
                String disclaimer,
                String fallbackText
        ) {
            this(parsedSuccessfully, null, iqbal, kushalnagar, hasUnknownTrain, noTrainsWindow, disclaimer, fallbackText);
        }

        public ParsedStatus(
                boolean parsedSuccessfully,
                GatePrediction kottikulam,
                GatePrediction iqbal,
                GatePrediction kushalnagar,
                boolean hasUnknownTrain,
                boolean noTrainsWindow,
                String disclaimer,
                String fallbackText
        ) {
            this.parsedSuccessfully = parsedSuccessfully;
            this.kottikulam = kottikulam;
            this.iqbal = iqbal;
            this.kushalnagar = kushalnagar;
            this.hasUnknownTrain = hasUnknownTrain;
            this.noTrainsWindow = noTrainsWindow;
            this.disclaimer = disclaimer == null ? "" : disclaimer.trim();
            this.fallbackText = fallbackText == null ? "" : fallbackText.trim();
        }
    }

    public static final class TrainRow {
        public final String number;
        public final String name;
        public final String location;
        public final String upcoming;
        public final String timeToUpcomingMinutes;
        public final String reasonInfo;
        public final boolean infoUnavailable;

        public TrainRow(
                String number,
                String name,
                String location,
                String upcoming,
                String timeToUpcomingMinutes,
                String reasonInfo
        ) {
            this.number = safe(number);
            this.name = safe(name);
            this.location = safe(location);
            this.upcoming = safe(upcoming);
            this.timeToUpcomingMinutes = safe(timeToUpcomingMinutes);
            this.reasonInfo = safe(reasonInfo);
            this.infoUnavailable = this.reasonInfo.toLowerCase().contains("dont have any info")
                    || this.reasonInfo.toLowerCase().contains("don't have any info");
        }

        private static String safe(String value) {
            return value == null ? "" : value.trim();
        }
    }

    public static ParsedStatus parseHtmlStatus(String htmlContent) {
        if (htmlContent == null || htmlContent.trim().isEmpty()) {
            return new ParsedStatus(false, null, null, false, false, "", "");
        }

        String plain = Html.fromHtml(htmlContent, Html.FROM_HTML_MODE_LEGACY).toString();
        String[] rawLines = plain.split("\\r?\\n");

        Boolean kottikulamOpen = null;
        Boolean iqbalOpen = null;
        Boolean kushalOpen = null;
        String kottikulamReason = "";
        String iqbalReason = "";
        String kushalReason = "";
        String kottikulamStatusAsOf = "";
        String iqbalStatusAsOf = "";
        String kushalStatusAsOf = "";
        String disclaimer = "";
        boolean hasUnknownTrain = false;
        boolean noTrainsWindow = false;
        String activeGate = "";

        for (String rawLine : rawLines) {
            String line = rawLine.replace('\u00A0', ' ').trim();
            if (line.isEmpty()) {
                continue;
            }

            Matcher kottikulamMatcher = KOTTIKULAM_STATUS_PATTERN.matcher(line);
            if (kottikulamMatcher.find()) {
                kottikulamOpen = "OPEN".equalsIgnoreCase(kottikulamMatcher.group(1));
                activeGate = "kottikulam";
                continue;
            }

            Matcher iqbalMatcher = IQBAL_STATUS_PATTERN.matcher(line);
            if (iqbalMatcher.find()) {
                iqbalOpen = "OPEN".equalsIgnoreCase(iqbalMatcher.group(1));
                activeGate = "iqbal";
                continue;
            }

            Matcher kushalMatcher = KUSHAL_STATUS_PATTERN.matcher(line);
            if (kushalMatcher.find()) {
                kushalOpen = "OPEN".equalsIgnoreCase(kushalMatcher.group(1));
                activeGate = "kushal";
                continue;
            }

            Matcher reasonMatcher = REASON_PATTERN.matcher(line);
            if (reasonMatcher.matches()) {
                String value = reasonMatcher.group(1) != null ? reasonMatcher.group(1).trim() : "";
                if (value.toLowerCase().contains("no train for at least")) {
                    noTrainsWindow = true;
                    kottikulamReason = value;
                    iqbalReason = value;
                    kushalReason = value;
                } else if ("kottikulam".equals(activeGate)) {
                    kottikulamReason = value;
                } else if ("iqbal".equals(activeGate)) {
                    iqbalReason = value;
                } else if ("kushal".equals(activeGate)) {
                    kushalReason = value;
                }
                continue;
            }

            Matcher statusMatcher = STATUS_AS_OF_PATTERN.matcher(line);
            if (statusMatcher.matches()) {
                String gateTag = statusMatcher.group(1);
                String value = statusMatcher.group(2) != null ? statusMatcher.group(2).trim() : "";
                if ("kottikulam".equalsIgnoreCase(gateTag) || "kotikulam".equalsIgnoreCase(gateTag)) {
                    kottikulamStatusAsOf = value;
                } else if ("iqbal".equalsIgnoreCase(gateTag)) {
                    iqbalStatusAsOf = value;
                } else if ("kushal".equalsIgnoreCase(gateTag)) {
                    kushalStatusAsOf = value;
                } else if ("kottikulam".equals(activeGate)) {
                    kottikulamStatusAsOf = value;
                } else if ("iqbal".equals(activeGate)) {
                    iqbalStatusAsOf = value;
                } else if ("kushal".equals(activeGate)) {
                    kushalStatusAsOf = value;
                }
                continue;
            }

            if (line.toLowerCase().contains("unknown info")
                    || line.toLowerCase().contains("spot it and identify")) {
                hasUnknownTrain = true;
                continue;
            }

            if (line.toLowerCase().contains("goods trains")) {
                disclaimer = line;
            }
        }

        if (iqbalOpen != null && kushalOpen != null) {
            GatePrediction kottikulamPrediction = kottikulamOpen != null
                    ? new GatePrediction(kottikulamOpen, kottikulamReason, kottikulamStatusAsOf)
                    : null;
            return new ParsedStatus(
                    true,
                    kottikulamPrediction,
                    new GatePrediction(iqbalOpen, iqbalReason, iqbalStatusAsOf),
                    new GatePrediction(kushalOpen, kushalReason, kushalStatusAsOf),
                    hasUnknownTrain,
                    noTrainsWindow,
                    disclaimer,
                    ""
            );
        }

        return new ParsedStatus(false, null, null, false, false, "", plain.trim());
    }

    public static boolean isValidJson(String message) {
        if (message == null) {
            return false;
        }
        String trimmed = message.trim();
        if (!(trimmed.startsWith("{") || trimmed.startsWith("["))) {
            return false;
        }
        try {
            new JSONObject(trimmed);
            return true;
        } catch (JSONException e1) {
            try {
                new JSONArray(trimmed);
                return true;
            } catch (JSONException e2) {
                return false;
            }
        }
    }

    public static List<TrainRow> parseTrainTable(String jsonString) {
        List<TrainRow> rows = new ArrayList<>();
        try {
            JSONArray jsonArray = new JSONArray(jsonString);
            for (int i = 0; i < jsonArray.length(); i++) {
                JSONObject obj = jsonArray.optJSONObject(i);
                if (obj == null) {
                    continue;
                }
                String number = obj.optString("Number", "").trim();
                String name = obj.optString("Name", "").trim();
                if (i == 0 && "Number".equalsIgnoreCase(number) && "Name".equalsIgnoreCase(name)) {
                    continue;
                }
                String location = obj.optString("Location", "");
                String upcoming = obj.optString("Upcoming", "");
                String timeToUs = obj.optString("Time to US(m)", "");
                String reasonInfo = obj.optString("Reason Info", "");
                rows.add(new TrainRow(number, name, location, upcoming, timeToUs, reasonInfo));
            }
        } catch (JSONException ignored) {
            return rows;
        }
        return rows;
    }
}
