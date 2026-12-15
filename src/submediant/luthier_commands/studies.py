"""Explicit checkout-only adapters; scientific implementations remain historical."""
from submediant.luthier_command_base import LegacyStudyCommand


class FamilyBodyCommand(LegacyStudyCommand):
    """Fit detailed viola and cello bodies and render the trio.

    Checkout-only adapter for ``scripts.luthier_family_body.main``. Run
    ``luthier family-body --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> FamilyBodyCommand.get_name()
        'family-body'
    """
    name = 'family-body'
    description = 'Fit detailed viola and cello bodies and render the trio'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_family_body import main
        return main(arguments)


class ViolinTrioCommand(LegacyStudyCommand):
    """Audition the provisional physical violin in Thread of Dusk.

    Checkout-only adapter for ``scripts.luthier_violin_trio.main``. Run
    ``luthier violin-trio --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> ViolinTrioCommand.get_name()
        'violin-trio'
    """
    name = 'violin-trio'
    description = 'Audition the provisional physical violin in Thread of Dusk'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_violin_trio import main
        return main(arguments)


class BodyPolesCommand(LegacyStudyCommand):
    """Lower body modes versus high-frequency compensation.

    Checkout-only adapter for ``scripts.luthier_body_pole_study.main``. Run
    ``luthier body-poles --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> BodyPolesCommand.get_name()
        'body-poles'
    """
    name = 'body-poles'
    description = 'Lower body modes versus high-frequency compensation'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_body_pole_study import main
        return main(arguments)


class SourceBodyPhraseCommand(LegacyStudyCommand):
    """Source/body factorial with identical frozen harmonic correction.

    Checkout-only adapter for ``scripts.luthier_source_body_phrase.main``. Run
    ``luthier source-body-phrase --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> SourceBodyPhraseCommand.get_name()
        'source-body-phrase'
    """
    name = 'source-body-phrase'
    description = 'Source/body factorial with identical frozen harmonic correction'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_source_body_phrase import main
        return main(arguments)


class PhraseWindowsCommand(LegacyStudyCommand):
    """Window length versus harmonic movement on the frozen phrase.

    Checkout-only adapter for ``scripts.luthier_window_study.main``. Run
    ``luthier phrase-windows --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> PhraseWindowsCommand.get_name()
        'phrase-windows'
    """
    name = 'phrase-windows'
    description = 'Window length versus harmonic movement on the frozen phrase'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_window_study import main
        return main(arguments)


class PhraseComboCommand(LegacyStudyCommand):
    """Continuous expressive reference versus combined violin audition.

    Checkout-only adapter for ``scripts.luthier_phrase_combo_study.main``. Run
    ``luthier phrase-combo --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> PhraseComboCommand.get_name()
        'phrase-combo'
    """
    name = 'phrase-combo'
    description = 'Continuous expressive reference versus combined violin audition'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_phrase_combo_study import main
        return main(arguments)


class HarmonicComboCommand(LegacyStudyCommand):
    """Targeted harmonic balance and sustained movement factorial.

    Checkout-only adapter for ``scripts.luthier_harmonic_combo_study.main``. Run
    ``luthier harmonic-combo --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> HarmonicComboCommand.get_name()
        'harmonic-combo'
    """
    name = 'harmonic-combo'
    description = 'Targeted harmonic balance and sustained movement factorial'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_harmonic_combo_study import main
        return main(arguments)


class HarmonicDetailCommand(LegacyStudyCommand):
    """Sustained harmonic placement and motion diagnostics.

    Checkout-only adapter for ``scripts.luthier_harmonic_detail_study.main``. Run
    ``luthier harmonic-detail --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> HarmonicDetailCommand.get_name()
        'harmonic-detail'
    """
    name = 'harmonic-detail'
    description = 'Sustained harmonic placement and motion diagnostics'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_harmonic_detail_study import main
        return main(arguments)


class CrispnessCommand(LegacyStudyCommand):
    """Shelf versus onset-local brightness diagnostics.

    Checkout-only adapter for ``scripts.luthier_crispness_study.main``. Run
    ``luthier crispness --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> CrispnessCommand.get_name()
        'crispness'
    """
    name = 'crispness'
    description = 'Shelf versus onset-local brightness diagnostics'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_crispness_study import main
        return main(arguments)


class SpectralBalanceCommand(LegacyStudyCommand):
    """Frozen-body balance, excitation and texture diagnostics.

    Checkout-only adapter for ``scripts.luthier_spectral_balance_study.main``. Run
    ``luthier spectral-balance --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> SpectralBalanceCommand.get_name()
        'spectral-balance'
    """
    name = 'spectral-balance'
    description = 'Frozen-body balance, excitation and texture diagnostics'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_spectral_balance_study import main
        return main(arguments)


class ViolinCandidatesCommand(LegacyStudyCommand):
    """Fit and replay unparented offline reference violin candidates.

    Checkout-only adapter for ``scripts.luthier_violin_candidate_study.main``. Run
    ``luthier violin-candidates --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> ViolinCandidatesCommand.get_name()
        'violin-candidates'
    """
    name = 'violin-candidates'
    description = 'Fit and replay unparented offline reference violin candidates'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_violin_candidate_study import main
        return main(arguments)


class FixedBoundaryCommand(LegacyStudyCommand):
    """Fixed cuts, resonance attribution and enriched rendering.

    Checkout-only adapter for ``scripts.luthier_fixed_boundary_study.main``. Run
    ``luthier fixed-boundary --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> FixedBoundaryCommand.get_name()
        'fixed-boundary'
    """
    name = 'fixed-boundary'
    description = 'Fixed cuts, resonance attribution and enriched rendering'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_fixed_boundary_study import main
        return main(arguments)


class NumericalAttributionCommand(LegacyStudyCommand):
    """Separate mesh and reduction error.

    Checkout-only adapter for ``scripts.luthier_numerical_attribution.main``. Run
    ``luthier numerical-attribution --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> NumericalAttributionCommand.get_name()
        'numerical-attribution'
    """
    name = 'numerical-attribution'
    description = 'Separate mesh and reduction error'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_numerical_attribution import main
        return main(arguments)


class NumericalFixesCommand(LegacyStudyCommand):
    """Shared-model numerical refinement and rendering.

    Checkout-only adapter for ``scripts.luthier_numerical_fixes_study.main``. Run
    ``luthier numerical-fixes --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> NumericalFixesCommand.get_name()
        'numerical-fixes'
    """
    name = 'numerical-fixes'
    description = 'Shared-model numerical refinement and rendering'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_numerical_fixes_study import main
        return main(arguments)


class WidebandChecksCommand(LegacyStudyCommand):
    """Fixed-model high-frequency numerical checks.

    Checkout-only adapter for ``scripts.luthier_wideband_study.main``. Run
    ``luthier wideband-checks --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> WidebandChecksCommand.get_name()
        'wideband-checks'
    """
    name = 'wideband-checks'
    description = 'Fixed-model high-frequency numerical checks'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_wideband_study import main
        return main(arguments)


class BroadSearchCommand(LegacyStudyCommand):
    """Broad separate-source mechanism investigations.

    Checkout-only adapter for ``scripts.luthier_broad_study.main``. Run
    ``luthier broad-search --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> BroadSearchCommand.get_name()
        'broad-search'
    """
    name = 'broad-search'
    description = 'Broad separate-source mechanism investigations'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_broad_study import main
        return main(arguments)


class ReferenceVariationCommand(LegacyStudyCommand):
    """Descriptive source and played-string reference variation.

    Checkout-only adapter for ``scripts.luthier_reference_variation.main``. Run
    ``luthier reference-variation --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> ReferenceVariationCommand.get_name()
        'reference-variation'
    """
    name = 'reference-variation'
    description = 'Descriptive source and played-string reference variation'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_reference_variation import main
        return main(arguments)


class SourceInferenceCommand(LegacyStudyCommand):
    """Source-separated physical body inference and bounds.

    Checkout-only adapter for ``scripts.luthier_source_inference_study.main``. Run
    ``luthier source-inference --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> SourceInferenceCommand.get_name()
        'source-inference'
    """
    name = 'source-inference'
    description = 'Source-separated physical body inference and bounds'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_source_inference_study import main
        return main(arguments)


class DimensionsCommand(LegacyStudyCommand):
    """Measured bounds and geometry-response surfaces.

    Checkout-only adapter for ``scripts.luthier_dimensions_study.main``. Run
    ``luthier dimensions --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> DimensionsCommand.get_name()
        'dimensions'
    """
    name = 'dimensions'
    description = 'Measured bounds and geometry-response surfaces'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_dimensions_study import main
        return main(arguments)


class CouplingCommand(LegacyStudyCommand):
    """Mechanical soundpost and cavity topology study.

    Checkout-only adapter for ``scripts.luthier_coupling_study.main``. Run
    ``luthier coupling --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> CouplingCommand.get_name()
        'coupling'
    """
    name = 'coupling'
    description = 'Mechanical soundpost and cavity topology study'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_coupling_study import main
        return main(arguments)


class LandscapeCommand(LegacyStudyCommand):
    """Factorial error contours for body replacement.

    Checkout-only adapter for ``scripts.luthier_landscape_study.main``. Run
    ``luthier landscape --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> LandscapeCommand.get_name()
        'landscape'
    """
    name = 'landscape'
    description = 'Factorial error contours for body replacement'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_landscape_study import main
        return main(arguments)


class AssemblyCommand(LegacyStudyCommand):
    """Body assembly, radiation observations and percentile feature attribution.

    Checkout-only adapter for ``scripts.luthier_assembly_study.main``. Run
    ``luthier assembly --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> AssemblyCommand.get_name()
        'assembly'
    """
    name = 'assembly'
    description = 'Body assembly, radiation observations and percentile feature attribution'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_assembly_study import main
        return main(arguments)


class CutBodyCommand(LegacyStudyCommand):
    """Playable coupled cut-plate body experiment.

    Checkout-only adapter for ``scripts.luthier_cut_body_study.main``. Run
    ``luthier cut-body --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> CutBodyCommand.get_name()
        'cut-body'
    """
    name = 'cut-body'
    description = 'Playable coupled cut-plate body experiment'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_cut_body_study import main
        return main(arguments)


class FHolesCommand(LegacyStudyCommand):
    """Physical aperture airflow and cut-plate mechanics.

    Checkout-only adapter for ``scripts.luthier_fhole_study.main``. Run
    ``luthier f-holes --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> FHolesCommand.get_name()
        'f-holes'
    """
    name = 'f-holes'
    description = 'Physical aperture airflow and cut-plate mechanics'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_fhole_study import main
        return main(arguments)


class GeometryBodyCommand(LegacyStudyCommand):
    """Geometry-derived coupled plates, cavity and aperture study.

    Checkout-only adapter for ``scripts.luthier_geometry_study.main``. Run
    ``luthier geometry-body --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> GeometryBodyCommand.get_name()
        'geometry-body'
    """
    name = 'geometry-body'
    description = 'Geometry-derived coupled plates, cavity and aperture study'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_geometry_study import main
        return main(arguments)


class BuzzIsolationCommand(LegacyStudyCommand):
    """Registered pitched, body and contact isolation.

    Checkout-only adapter for ``scripts.luthier_buzz_study.main``. Run
    ``luthier buzz-isolation --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> BuzzIsolationCommand.get_name()
        'buzz-isolation'
    """
    name = 'buzz-isolation'
    description = 'Registered pitched, body and contact isolation'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_buzz_study import main
        return main(arguments)


class HollowReportCommand(LegacyStudyCommand):
    """Audited continuous hollow-body listening comparisons.

    Checkout-only adapter for ``scripts.luthier_hollow_report.main``. Run
    ``luthier hollow-report --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> HollowReportCommand.get_name()
        'hollow-report'
    """
    name = 'hollow-report'
    description = 'Audited continuous hollow-body listening comparisons'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_hollow_report import main
        return main(arguments)


class HollowBodyCommand(LegacyStudyCommand):
    """Registered cavity, direct-path and room hypotheses.

    Checkout-only adapter for ``scripts.luthier_hollow_study.main``. Run
    ``luthier hollow-body --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> HollowBodyCommand.get_name()
        'hollow-body'
    """
    name = 'hollow-body'
    description = 'Registered cavity, direct-path and room hypotheses'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_hollow_study import main
        return main(arguments)


class BodyResponseReportCommand(LegacyStudyCommand):
    """Audited percentile-first reduced-response report.

    Checkout-only adapter for ``scripts.luthier_body_response_report.main``. Run
    ``luthier body-response-report --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> BodyResponseReportCommand.get_name()
        'body-response-report'
    """
    name = 'body-response-report'
    description = 'Audited percentile-first reduced-response report'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_body_response_report import main
        return main(arguments)


class BodyResponseCommand(LegacyStudyCommand):
    """Registered reduced violin body response experiment.

    Checkout-only adapter for ``scripts.luthier_body_response_study.main``. Run
    ``luthier body-response --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> BodyResponseCommand.get_name()
        'body-response'
    """
    name = 'body-response'
    description = 'Registered reduced violin body response experiment'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_body_response_study import main
        return main(arguments)


class BodyFeedReportCommand(LegacyStudyCommand):
    """Audited body-feed curves and listening comparisons.

    Checkout-only adapter for ``scripts.luthier_body_feed_report.main``. Run
    ``luthier body-feed-report --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> BodyFeedReportCommand.get_name()
        'body-feed-report'
    """
    name = 'body-feed-report'
    description = 'Audited body-feed curves and listening comparisons'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_body_feed_report import main
        return main(arguments)


class BodyFeedCommand(LegacyStudyCommand):
    """Registered body-excitation cutoff experiment.

    Checkout-only adapter for ``scripts.luthier_body_feed_study.main``. Run
    ``luthier body-feed --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> BodyFeedCommand.get_name()
        'body-feed'
    """
    name = 'body-feed'
    description = 'Registered body-excitation cutoff experiment'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_body_feed_study import main
        return main(arguments)


class ExperimentComponentsCommand(LegacyStudyCommand):
    """Replay frozen score components and target harmonic deficits.

    Checkout-only adapter for ``scripts.luthier_experiment_components.main``. Run
    ``luthier experiment-components --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> ExperimentComponentsCommand.get_name()
        'experiment-components'
    """
    name = 'experiment-components'
    description = 'Replay frozen score components and target harmonic deficits'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_experiment_components import main
        return main(arguments)


class ExperimentReportCommand(LegacyStudyCommand):
    """Audited comparisons and plots for completed experiments.

    Checkout-only adapter for ``scripts.luthier_experiments_report.main``. Run
    ``luthier experiment-report --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> ExperimentReportCommand.get_name()
        'experiment-report'
    """
    name = 'experiment-report'
    description = 'Audited comparisons and plots for completed experiments'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_experiments_report import main
        return main(arguments)


class ExperimentsCommand(LegacyStudyCommand):
    """Registered local-source, dynamics and texture experiments.

    Checkout-only adapter for ``scripts.luthier_experiments.main``. Run
    ``luthier experiments --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> ExperimentsCommand.get_name()
        'experiments'
    """
    name = 'experiments'
    description = 'Registered local-source, dynamics and texture experiments'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_experiments import main
        return main(arguments)


class MatchedCommand(LegacyStudyCommand):
    """Register, extract controls, fit, analyze, report or audit matched bowed studies.

    Checkout-only adapter for ``scripts.bowed_matched_analysis.main``. Run
    ``luthier matched --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> MatchedCommand.get_name()
        'matched'
    """
    name = 'matched'
    description = 'Register, extract controls, fit, analyze, report or audit matched bowed studies'
    @staticmethod
    def invoke(arguments):
        from scripts.bowed_matched_analysis import main
        return main(arguments)


class BandsCommand(LegacyStudyCommand):
    """Frozen percentile bands and diagnostic removal.

    Checkout-only adapter for ``scripts.reference_band_study.main``. Run
    ``luthier bands --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> BandsCommand.get_name()
        'bands'
    """
    name = 'bands'
    description = 'Frozen percentile bands and diagnostic removal'
    @staticmethod
    def invoke(arguments):
        from scripts.reference_band_study import main
        return main(arguments)


class ResidualCommand(LegacyStudyCommand):
    """Frequency residual diagnosis.

    Checkout-only adapter for ``scripts.frequency_residual_study.main``. Run
    ``luthier residual --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> ResidualCommand.get_name()
        'residual'
    """
    name = 'residual'
    description = 'Frequency residual diagnosis'
    @staticmethod
    def invoke(arguments):
        from scripts.frequency_residual_study import main
        return main(arguments)


class TimbreCommand(LegacyStudyCommand):
    """Attack, decay and static timbre diagnostics; historical backfills.

    Checkout-only adapter for ``scripts.instrument_timbre_study.main``. Run
    ``luthier timbre --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> TimbreCommand.get_name()
        'timbre'
    """
    name = 'timbre'
    description = 'Attack, decay and static timbre diagnostics; historical backfills'
    @staticmethod
    def invoke(arguments):
        from scripts.instrument_timbre_study import main
        return main(arguments)


class ModelCommand(LegacyStudyCommand):
    """Physical description to unparented candidate.

    Checkout-only adapter for ``scripts.physical_modeler.main``. Run
    ``luthier model --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> ModelCommand.get_name()
        'model'
    """
    name = 'model'
    description = 'Physical description to unparented candidate'
    @staticmethod
    def invoke(arguments):
        from scripts.physical_modeler import main
        return main(arguments)


class TrioDynamicsCommand(LegacyStudyCommand):
    """Author and render wider dynamics with frozen physical trio models.

    Checkout-only adapter for ``scripts.render_trio_dynamics.main``. Run
    ``luthier trio-dynamics --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> TrioDynamicsCommand.get_name()
        'trio-dynamics'
    """
    name = 'trio-dynamics'
    description = 'Author and render wider dynamics with frozen physical trio models'
    @staticmethod
    def invoke(arguments):
        from scripts.render_trio_dynamics import main
        return main(arguments)


class FamilyBodyReportCommand(LegacyStudyCommand):
    """Report attack, decay and energy diagnostics for fitted family bodies.

    Checkout-only adapter for ``scripts.luthier_family_body_report.main``. Run
    ``luthier family-body-report --help`` for that workflow's stages, required inputs and
    output paths. Arguments and exit status are forwarded unchanged. Install the
    research dependencies and retain the registered artifacts before execution;
    discovery does not establish their availability. No fitting happens on import.

    Examples:
        >>> FamilyBodyReportCommand.get_name()
        'family-body-report'
    """
    name = 'family-body-report'
    description = 'Report attack, decay and energy diagnostics for fitted family bodies'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_family_body_report import main
        return main(arguments)



class VesselsCommand(LegacyStudyCommand):
    """Checkout-only adapter for ``scripts.luthier_vessel_study.main``.

    Tokens and exit status are forwarded unchanged; discovery does not establish
    research dependencies or retained artifact availability.
    """
    name = 'vessels'
    description = 'Register bottle and can resonances and a cave audition'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_vessel_study import main
        return main(arguments)


class CanContactCommand(LegacyStudyCommand):
    """Checkout-only adapter for ``scripts.luthier_can_contact.main``.

    Tokens and exit status are forwarded unchanged; discovery does not establish
    research dependencies or retained artifact availability.
    """
    name = 'can-contact'
    description = 'Compare can-only contact and structural responses'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_can_contact import main
        return main(arguments)


class LiquidMatrixCommand(LegacyStudyCommand):
    """Checkout-only adapter for ``scripts.luthier_liquid_matrix.main``.

    Tokens and exit status are forwarded unchanged; discovery does not establish
    research dependencies or retained artifact availability.
    """
    name = 'liquid-matrix'
    description = 'Compare vessel/liquid/fill parameters and air-only previews'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_liquid_matrix import main
        return main(arguments)
