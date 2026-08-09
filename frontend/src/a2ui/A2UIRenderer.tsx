import type { UIBlock } from "../types";
import ProgressTracker from "./ProgressTracker";
import PreferenceSummary from "./PreferenceSummary";
import CarCatalogue from "./CarCatalogue";
import ComparisonTable from "./ComparisonTable";
import DebugPanel from "./DebugPanel";
import FollowUpChips from "./FollowUpChips";
import BudgetSlider from "./BudgetSlider";
import FuelEstimator from "./FuelEstimator";

interface Props {
  block: UIBlock;
  onSelectCar?: (carId: string) => void;
  onSend?: (message: string) => void;
  onRefineBudget?: (value: number) => Promise<void> | void;
}

/**
 * The single switch that maps an agent-emitted A2UI block `type` to a React
 * component. Adding a new backend-driven screen = one new `case` here + one
 * matching builder function in `app/a2ui/components.py`. Nothing else in the
 * chat pipeline needs to change.
 */
export default function A2UIRenderer({ block, onSelectCar, onSend, onRefineBudget }: Props) {
  switch (block.type) {
    case "progress_tracker":
      return <ProgressTracker {...block.payload} />;
    case "preference_summary":
      return <PreferenceSummary {...block.payload} />;
    case "car_catalogue":
      return <CarCatalogue cars={block.payload.cars} onSelectCar={onSelectCar} />;
    case "comparison_table":
      return <ComparisonTable cars={block.payload.cars} />;
    case "debug_panel":
      return <DebugPanel {...block.payload} />;
    case "follow_up_chips":
      return <FollowUpChips chips={block.payload.chips} onSend={onSend} />;
    case "budget_slider":
      return <BudgetSlider {...block.payload} onRefine={onRefineBudget} />;
    case "fuel_estimator":
      return <FuelEstimator {...block.payload} />;
    default:
      return null;
  }
}
