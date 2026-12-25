package kanhangad_gate.asim.pp;

import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.ImageView;
import android.widget.TextView;

import androidx.annotation.NonNull;
import androidx.core.content.ContextCompat;
import androidx.recyclerview.widget.RecyclerView;
import androidx.transition.AutoTransition;
import androidx.transition.TransitionManager;

import com.google.android.material.button.MaterialButton;
import com.google.android.material.card.MaterialCardView;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

public class TrainStatusAdapter extends RecyclerView.Adapter<TrainStatusAdapter.ViewHolder> {
    public interface OnSpotTrainClickListener {
        void onSpotTrain(String trainNumber);
    }

    private final List<GateStatusParser.TrainRow> items = new ArrayList<>();
    private final Set<String> spottableTrainNumbers = new HashSet<>();
    private final Set<Integer> expandedPositions = new HashSet<>();
    private final OnSpotTrainClickListener spotListener;
    private RecyclerView attachedRecyclerView;

    public TrainStatusAdapter(OnSpotTrainClickListener spotListener) {
        this.spotListener = spotListener;
    }

    public void submitData(List<GateStatusParser.TrainRow> newItems, List<String> spottableNumbers) {
        items.clear();
        if (newItems != null) {
            items.addAll(newItems);
        }
        spottableTrainNumbers.clear();
        if (spottableNumbers != null) {
            spottableTrainNumbers.addAll(spottableNumbers);
        }
        expandedPositions.clear();
        notifyDataSetChanged();
    }

    public void updateSpottableNumbers(List<String> spottableNumbers) {
        spottableTrainNumbers.clear();
        if (spottableNumbers != null) {
            spottableTrainNumbers.addAll(spottableNumbers);
        }
        notifyDataSetChanged();
    }

    @Override
    public void onAttachedToRecyclerView(@NonNull RecyclerView recyclerView) {
        super.onAttachedToRecyclerView(recyclerView);
        this.attachedRecyclerView = recyclerView;
    }

    @Override
    public void onDetachedFromRecyclerView(@NonNull RecyclerView recyclerView) {
        super.onDetachedFromRecyclerView(recyclerView);
        this.attachedRecyclerView = null;
    }

    @NonNull
    @Override
    public ViewHolder onCreateViewHolder(@NonNull ViewGroup parent, int viewType) {
        View view = LayoutInflater.from(parent.getContext())
                .inflate(R.layout.item_train_status, parent, false);
        return new ViewHolder(view);
    }

    @Override
    public void onBindViewHolder(@NonNull ViewHolder holder, int position) {
        GateStatusParser.TrainRow row = items.get(position);
        boolean isExpanded = expandedPositions.contains(position);
        holder.bind(row, isExpanded, spottableTrainNumbers.contains(row.number), spotListener, v -> {
            int adapterPos = holder.getAdapterPosition();
            if (adapterPos == RecyclerView.NO_POSITION) {
                return;
            }
            if (attachedRecyclerView != null) {
                AutoTransition transition = new AutoTransition();
                transition.setDuration(180);
                TransitionManager.beginDelayedTransition(attachedRecyclerView, transition);
            }
            if (expandedPositions.contains(adapterPos)) {
                expandedPositions.remove(adapterPos);
            } else {
                expandedPositions.add(adapterPos);
            }
            notifyItemChanged(adapterPos);
        });
    }

    @Override
    public int getItemCount() {
        return items.size();
    }

    static class ViewHolder extends RecyclerView.ViewHolder {
        private final MaterialCardView card;
        private final TextView tvNumber;
        private final TextView tvName;
        private final TextView tvEta;
        private final TextView tvLocation;
        private final TextView tvUpcoming;
        private final View expandedContainer;
        private final TextView tvReasonInfo;
        private final MaterialButton btnSpot;
        private final ImageView ivChevron;

        ViewHolder(@NonNull View itemView) {
            super(itemView);
            card = (MaterialCardView) itemView;
            tvNumber = itemView.findViewById(R.id.tv_train_number);
            tvName = itemView.findViewById(R.id.tv_train_name);
            tvEta = itemView.findViewById(R.id.tv_train_eta);
            tvLocation = itemView.findViewById(R.id.tv_train_location);
            tvUpcoming = itemView.findViewById(R.id.tv_train_upcoming);
            expandedContainer = itemView.findViewById(R.id.container_train_details);
            tvReasonInfo = itemView.findViewById(R.id.tv_train_reason_info);
            btnSpot = itemView.findViewById(R.id.btn_spot_this_train);
            ivChevron = itemView.findViewById(R.id.iv_expand_chevron);
        }

        void bind(
                GateStatusParser.TrainRow row,
                boolean expanded,
                boolean canSpot,
                OnSpotTrainClickListener spotListener,
                View.OnClickListener toggleListener
        ) {
            tvNumber.setText(row.number.isEmpty() ? "—" : row.number);
            tvName.setText(row.name.isEmpty() ? row.number : row.name);

            String eta = row.timeToUpcomingMinutes;
            if (eta.isEmpty() || "N/A".equalsIgnoreCase(eta)) {
                tvEta.setVisibility(View.GONE);
            } else {
                tvEta.setVisibility(View.VISIBLE);
                tvEta.setText(eta + "m");
            }

            tvLocation.setText(displayOrDash(row.location));
            tvUpcoming.setText(displayOrDash(row.upcoming));

            int strokeColor = ContextCompat.getColor(
                    itemView.getContext(),
                    row.infoUnavailable ? R.color.kze_warn_stroke : R.color.kze_surface_stroke
            );
            card.setStrokeColor(strokeColor);

            String infoText = row.reasonInfo;
            if (infoText.isEmpty() || "[]".equals(infoText)) {
                infoText = "No additional live location notes available.";
            }
            tvReasonInfo.setText(cleanBracketedInfo(infoText));

            expandedContainer.setVisibility(expanded ? View.VISIBLE : View.GONE);
            ivChevron.setRotation(expanded ? 180f : 0f);

            if (canSpot && spotListener != null && !row.number.isEmpty()) {
                btnSpot.setVisibility(View.VISIBLE);
                btnSpot.setOnClickListener(v -> spotListener.onSpotTrain(row.number));
            } else {
                btnSpot.setVisibility(View.GONE);
                btnSpot.setOnClickListener(null);
            }

            card.setOnClickListener(toggleListener);
        }

        private static String displayOrDash(String value) {
            if (value == null || value.trim().isEmpty() || "N/A".equalsIgnoreCase(value.trim())) {
                return "Unavailable";
            }
            return value.trim();
        }

        private static String cleanBracketedInfo(String raw) {
            String trimmed = raw.trim();
            if (trimmed.startsWith("[") && trimmed.endsWith("]") && trimmed.length() >= 2) {
                trimmed = trimmed.substring(1, trimmed.length() - 1).trim();
                if ((trimmed.startsWith("'") && trimmed.endsWith("'"))
                        || (trimmed.startsWith("\"") && trimmed.endsWith("\""))) {
                    if (trimmed.length() >= 2) {
                        trimmed = trimmed.substring(1, trimmed.length() - 1);
                    }
                }
                trimmed = trimmed.replace("', '", "\n").replace("\", \"", "\n");
            }
            return trimmed.isEmpty() ? "No additional live location notes available." : trimmed;
        }
    }
}
