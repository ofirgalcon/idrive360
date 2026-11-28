<?php

use CFPropertyList\CFPropertyList;
use munkireport\processors\Processor;

class Idrive360_processor extends Processor
{
    public function run($plist)
    {
        // Check if we have data
        if (! $plist) {
            throw new Exception("Error Processing Request: No property list found", 1);
        }

        // Parse plist data
        $parser = new CFPropertyList();
        $parser->parse($plist, CFPropertyList::FORMAT_XML);
        $data = $parser->toArray();

        // Create model and initialize all fields to null to prevent stale data
        $model = Idrive360_model::firstOrNew(['serial_number' => $this->serial_number]);
        $modelData = array_fill_keys($model->getFillable(), null);
        $modelData['serial_number'] = $this->serial_number;

        // Overlay values from client
        if (is_array($data)) {
            foreach ($data as $key => $value) {
                if (! array_key_exists($key, $modelData)) {
                    continue;
                }

                // Convert arrays to JSON for storage in TEXT columns
                if (is_array($value)) {
                    $modelData[$key] = json_encode($value);
                } else {
                    $modelData[$key] = $value;
                }
            }
        }

        $model->fill($modelData);
        $model->save();

        return $this;
    }
}

