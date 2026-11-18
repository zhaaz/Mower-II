function plot_marker_offset_history_xy()
%PLOT_MARKER_OFFSET_HISTORY_XY Vergleicht Marker-Offset-Kalibrierungen in XY.
%
% Nach dem Start können beliebig viele TXT-Dateien aus
% data/kalibrierung/historie ausgewählt werden. Pro Datei werden sämtliche
% Einzelvektoren marker_to_reflector_robot als Kreise und deren Mittelwert
% als großer Stern derselben Farbe in einem gemeinsamen Plot dargestellt.

    scriptPath = mfilename('fullpath');
    projectRoot = fileparts(fileparts(fileparts(scriptPath)));
    historyDir = fullfile(projectRoot, 'data', 'kalibrierung', 'historie');

    if ~isfolder(historyDir)
        historyDir = pwd;
    end

    [selectedFiles, selectedPath] = uigetfile( ...
        fullfile(historyDir, '*_marker_offset.txt'), ...
        'Kalibrierhistorien auswählen', ...
        'MultiSelect', 'on');

    if isequal(selectedFiles, 0)
        disp('Keine Kalibrierhistorie ausgewählt.');
        return;
    end

    if ischar(selectedFiles) || isstring(selectedFiles)
        selectedFiles = cellstr(selectedFiles);
    end

    fileCount = numel(selectedFiles);
    colors = lines(fileCount);

    figure('Name', 'Marker-/Reflektoroffset – XY-Vergleich', 'Color', 'w');
    axesHandle = axes();
    hold(axesHandle, 'on');
    grid(axesHandle, 'on');
    axis(axesHandle, 'equal');

    for fileIndex = 1:fileCount
        fileName = selectedFiles{fileIndex};
        filePath = fullfile(selectedPath, fileName);
        [xyValues, meanXY] = readMarkerOffsetHistory(filePath);
        color = colors(fileIndex, :);
        [~, displayName] = fileparts(fileName);

        scatter(axesHandle, xyValues(:, 1), xyValues(:, 2), ...
            60, color, 'o', 'filled', ...
            'MarkerEdgeColor', 'k', ...
            'DisplayName', sprintf('%s – Einzelpunkte', displayName));

        scatter(axesHandle, meanXY(1), meanXY(2), ...
            190, color, 'p', 'filled', ...
            'MarkerEdgeColor', 'k', ...
            'LineWidth', 1.2, ...
            'DisplayName', sprintf('%s – Mittelwert', displayName));
    end

    xlabel(axesHandle, 'marker\_to\_reflector\_robot X [mm]');
    ylabel(axesHandle, 'marker\_to\_reflector\_robot Y [mm]');
    title(axesHandle, 'XY-Vergleich der Marker-/Reflektoroffset-Kalibrierungen');
    legend(axesHandle, 'Location', 'best', 'Interpreter', 'none');
    hold(axesHandle, 'off');
end


function [xyValues, meanXY] = readMarkerOffsetHistory(filePath)
% Liest Einzelvektoren und Mittelwert aus einer Detailhistorien-TXT-Datei.

    fileText = fileread(filePath);
    numberPattern = '[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?';

    vectorPattern = [ ...
        'marker_to_reflector_robot:\s*X=(' numberPattern ')' ...
        ',\s*Y=(' numberPattern ')' ...
        ',\s*Z=(' numberPattern ')'];
    vectorTokens = regexp(fileText, vectorPattern, 'tokens');

    if isempty(vectorTokens)
        error('Datei %s enthält keine Einzelvektoren.', filePath);
    end

    xyValues = zeros(numel(vectorTokens), 2);
    for pointIndex = 1:numel(vectorTokens)
        xyValues(pointIndex, 1) = str2double(vectorTokens{pointIndex}{1});
        xyValues(pointIndex, 2) = str2double(vectorTokens{pointIndex}{2});
    end

    meanPattern = [ ...
        'Mittelwert aus\s+\d+\s+Einzelvektoren\s*\[mm\]:\s*X=(' numberPattern ')' ...
        ',\s*Y=(' numberPattern ')' ...
        ',\s*Z=(' numberPattern ')'];
    meanTokens = regexp(fileText, meanPattern, 'tokens', 'once');

    if isempty(meanTokens)
        meanPattern = [ ...
            '(?:Übernommen|Übernommen\s*/\s*Mittelwert)\s*\[mm\]:\s*X=(' numberPattern ')' ...
            ',\s*Y=(' numberPattern ')' ...
            ',\s*Z=(' numberPattern ')'];
        meanTokens = regexp(fileText, meanPattern, 'tokens', 'once');
    end

    if isempty(meanTokens)
        meanXY = mean(xyValues, 1);
    else
        meanXY = [str2double(meanTokens{1}), str2double(meanTokens{2})];
    end
end
