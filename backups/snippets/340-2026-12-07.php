if ( ! function_exists( 'tj360_jp_on' ) ) {
    function tj360_jp_on() {
        // Live on every job page (Google's Rich Results Test passed on the preview, 22 Nov 2026).
        return is_singular( 'job_listing' ) && ! isset( $_GET['oldschema'] );
    }
    function tj360_jp_countries( $text ) {
        $map = array( 'india' => array( 'IN', 'India' ), 'united states' => array( 'US', 'United States' ), 'usa' => array( 'US', 'United States' ),
            'united kingdom' => array( 'GB', 'United Kingdom' ), 'canada' => array( 'CA', 'Canada' ), 'australia' => array( 'AU', 'Australia' ),
            'germany' => array( 'DE', 'Germany' ), 'singapore' => array( 'SG', 'Singapore' ), 'portugal' => array( 'PT', 'Portugal' ),
            'brazil' => array( 'BR', 'Brazil' ), 'philippines' => array( 'PH', 'Philippines' ), 'mexico' => array( 'MX', 'Mexico' ),
            'netherlands' => array( 'NL', 'Netherlands' ), 'france' => array( 'FR', 'France' ), 'spain' => array( 'ES', 'Spain' ),
            'ireland' => array( 'IE', 'Ireland' ), 'japan' => array( 'JP', 'Japan' ), 'united arab emirates' => array( 'AE', 'United Arab Emirates' ),
            'dubai' => array( 'AE', 'United Arab Emirates' ), 'poland' => array( 'PL', 'Poland' ), 'israel' => array( 'IL', 'Israel' ) );
        $cities = '~\b(bengaluru|bangalore|hyderabad|pune|chennai|mumbai|delhi|new delhi|gurgaon|gurugram|noida|kolkata|ahmedabad|sanand|kochi|coimbatore|hosur|trivandrum|thiruvananthapuram|mysuru|mysore|chandigarh|jaipur|indore|nagpur|vadodara)\b~i';
        $found = array();
        $t = ' ' . strtolower( (string) $text ) . ' ';
        foreach ( $map as $k => $v ) { if ( preg_match( '~\b' . preg_quote( $k, '~' ) . '\b~', $t ) ) { $found[ $v[0] ] = $v; } }
        if ( ! isset( $found['IN'] ) && preg_match( $cities, $t ) ) { $found['IN'] = array( 'IN', 'India' ); }
        // Worldwide tech hubs, so locations outside India are recognised too (3 Dec 2026).
		$hubs = array(
			'US' => array( 'United States', '/\b(san francisco|new york|nyc|seattle|austin|boston|chicago|los angeles|denver|atlanta|dallas|houston|miami|silicon valley|bay area|mountain view|palo alto|san jose|san diego|sunnyvale|menlo park|redmond|portland|phoenix|raleigh|pittsburgh|philadelphia|washington dc)\b/' ),
			'GB' => array( 'United Kingdom', '/\b(london|manchester|edinburgh|glasgow|bristol|cambridge|oxford|leeds|birmingham|belfast|uk)\b/' ),
			'DE' => array( 'Germany', '/\b(berlin|munich|hamburg|frankfurt|cologne|stuttgart|dusseldorf)\b/' ),
			'FR' => array( 'France', '/\b(paris|lyon|toulouse)\b/' ),
			'NL' => array( 'Netherlands', '/\b(amsterdam|rotterdam|eindhoven|utrecht)\b/' ),
			'IE' => array( 'Ireland', '/\b(dublin|ireland)\b/' ),
			'ES' => array( 'Spain', '/\b(madrid|barcelona)\b/' ),
			'PT' => array( 'Portugal', '/\b(lisbon|porto)\b/' ),
			'PL' => array( 'Poland', '/\b(warsaw|krakow|wroclaw)\b/' ),
			'SE' => array( 'Sweden', '/\b(stockholm|sweden)\b/' ),
			'CH' => array( 'Switzerland', '/\b(zurich|geneva|switzerland)\b/' ),
			'CA' => array( 'Canada', '/\b(toronto|vancouver|montreal|ottawa|calgary|waterloo)\b/' ),
			'AU' => array( 'Australia', '/\b(sydney|melbourne|brisbane)\b/' ),
			'AE' => array( 'United Arab Emirates', '/\b(abu dhabi|uae)\b/' ),
			'JP' => array( 'Japan', '/\b(tokyo|japan)\b/' ),
			'IL' => array( 'Israel', '/\b(tel aviv)\b/' ),
		);
		foreach ( $hubs as $code => $h ) {
			if ( ! isset( $found[ $code ] ) && preg_match( $h[1], $t ) ) {
				$found[ $code ] = array( $code, $h[0] );
			}
		}
		return array_values( $found );
    }
    function tj360_jp_salary( $text ) {
        $num = '([0-9][0-9,]*(?:\.[0-9]+)?)\s*([kK])?';
        $cur = '(\$|US\$|USD|INR|Rs\.?|\x{20B9})';
        $rx  = '~' . $cur . '\s*' . $num . '\s*(?:(?:-|\x{2013}|to)\s*' . $cur . '?\s*' . $num . ')?\s*(?:/|per\s*)\s*(hr|hour|month|mo|year|yr|annum)\b~iu';
        if ( ! preg_match( $rx, (string) $text, $m ) ) { return null; }
        $v = function ( $n, $k ) { $x = (float) str_replace( ',', '', $n ); return $k ? $x * 1000 : $x; };
        $currency = ( false !== stripos( $m[1], 'INR' ) || false !== stripos( $m[1], 'Rs' ) || "\xE2\x82\xB9" === $m[1] ) ? 'INR' : 'USD';
        $unit = strtolower( $m[7] );
        $unit = in_array( $unit, array( 'hr', 'hour' ), true ) ? 'HOUR' : ( in_array( $unit, array( 'month', 'mo' ), true ) ? 'MONTH' : 'YEAR' );
        $min = $v( $m[2], $m[3] );
        $val = array( '@type' => 'QuantitativeValue', 'unitText' => $unit );
        if ( ! empty( $m[5] ) ) { $val['minValue'] = $min; $val['maxValue'] = $v( $m[5], $m[6] ); } else { $val['value'] = $min; }
        if ( $min <= 0 ) { return null; }
        return array( '@type' => 'MonetaryAmount', 'currency' => $currency, 'value' => $val );
    }
    function tj360_jp_fix( $s, $post ) {
        $id      = $post->ID;
        $company = trim( (string) get_post_meta( $id, '_company_name', true ) );
        $title   = html_entity_decode( get_the_title( $id ), ENT_QUOTES, 'UTF-8' );
        if ( $company ) { $title = preg_replace( '~\s+at\s+' . preg_quote( $company, '~' ) . '\s*$~i', '', $title ); }
        $s['title'] = trim( $title );
        $raw  = preg_replace( '~<!--.*?-->~s', '', (string) $post->post_content );
        $desc = wp_kses( wpautop( $raw ), array( 'p' => array(), 'br' => array(), 'ul' => array(), 'ol' => array(), 'li' => array(),
            'strong' => array(), 'b' => array(), 'em' => array(), 'h2' => array(), 'h3' => array(), 'h4' => array() ) );
        $desc = force_balance_tags( $desc );
        $desc = trim( preg_replace( '~\s+~', ' ', preg_replace( '~<p>\s*</p>~', '', $desc ) ) );
        $desc = preg_replace( '~^(\s*</[a-z0-9]+>)+~i', '', $desc );
        if ( strlen( $desc ) > 200 ) { $s['description'] = function_exists( 'mb_substr' ) ? mb_substr( $desc, 0, 20000 ) : substr( $desc, 0, 20000 ); }
        // Employment type from the job's own type; the AI-work platforms hire contractors.
        $types = wp_get_post_terms( $id, 'job_listing_type', array( 'fields' => 'slugs' ) );
        $types = is_wp_error( $types ) ? array() : $types;
        $emp = array();
        foreach ( $types as $t ) {
            if ( false !== strpos( $t, 'full' ) ) { $emp[] = 'FULL_TIME'; }
            elseif ( false !== strpos( $t, 'part' ) ) { $emp[] = 'PART_TIME'; }
            elseif ( preg_match( '~contract|freelanc~', $t ) ) { $emp[] = 'CONTRACTOR'; }
            elseif ( false !== strpos( $t, 'intern' ) ) { $emp[] = 'INTERN'; }
            elseif ( false !== strpos( $t, 'temp' ) ) { $emp[] = 'TEMPORARY'; }
        }
        if ( preg_match( '~^(mercor|alignerr|micro1|ethos|handshake)~i', $company ) ) { $emp = array( 'CONTRACTOR' ); }
        elseif ( ! $emp && preg_match( '~\bintern(ship)?\b~i', $title ) ) { $emp = array( 'INTERN' ); }
        if ( $emp ) { $s['employmentType'] = count( $emp ) > 1 ? array_values( array_unique( $emp ) ) : $emp[0]; } else { unset( $s['employmentType'] ); }
        // Employer: its own name and real logo; never TechJobs360's.
        $org = array( '@type' => 'Organization', 'name' => $company ? $company : ( isset( $s['hiringOrganization']['name'] ) ? $s['hiringOrganization']['name'] : '' ) );
        if ( function_exists( 'tj360_real_logo_id' ) ) { $rid = tj360_real_logo_id( $org['name'] ); if ( $rid ) { $u = wp_get_attachment_image_url( $rid, 'full' ); if ( $u ) { $org['logo'] = $u; } } }
        $s['hiringOrganization'] = $org;
        // Where: remote jobs are TELECOMMUTE with the countries that may apply.
        $loc    = trim( (string) get_post_meta( $id, '_job_location', true ) );
        $remote = preg_match( '~\bremote\b~i', $loc . ' ' . $title ) || in_array( 'remote', $types, true );
        // The location field decides the country; the description only when the field names none.
        $where  = tj360_jp_countries( $loc );
        // US state codes ("San Francisco, CA") count as the United States; capitals in the location field only.
        if ( ! $where && preg_match( '/,\s*(AL|AK|AZ|AR|CA|CO|CT|FL|GA|HI|IA|ID|IL|KS|KY|LA|MA|MD|ME|MI|MN|MO|MS|MT|NC|ND|NE|NH|NJ|NM|NV|NY|OH|OK|OR|PA|RI|SC|SD|TN|TX|UT|VA|VT|WA|WI|WV|WY|DC)\b/', $loc ) ) { $where = array( array( 'US', 'United States' ) ); }
        if ( ! $where ) { $where = tj360_jp_countries( wp_strip_all_tags( substr( $raw, 0, 1500 ) ) ); }
        if ( $remote ) {
            $s['jobLocationType'] = 'TELECOMMUTE';
            $req = array();
            foreach ( $where as $c ) { $req[] = array( '@type' => 'Country', 'name' => $c[1] ); }
            if ( $req ) { $s['applicantLocationRequirements'] = 1 === count( $req ) ? $req[0] : $req; } else { unset( $s['applicantLocationRequirements'] ); }
            unset( $s['jobLocation'] );   // a remote job has no street address
        } else {
            unset( $s['applicantLocationRequirements'], $s['jobLocationType'] );
            if ( $loc ) {
                $s['jobLocation'] = array( '@type' => 'Place', 'address' => array( '@type' => 'PostalAddress',
                    'addressLocality' => $loc, 'addressCountry' => $where ? $where[0][0] : 'IN' ) );
            }
        }
        $pay = get_post_meta( $id, '_job_salary', true );
        $sal = tj360_jp_salary( $pay ? $pay : wp_strip_all_tags( substr( $raw, 0, 4000 ) ) );
        if ( $sal ) { $s['baseSalary'] = $sal; } else { unset( $s['baseSalary'] ); }
        $s['directApply'] = false;
        return $s;
    }
}
add_action( 'template_redirect', function () {
    if ( ! tj360_jp_on() ) { return; }
    $post = get_queried_object();
    if ( ! $post || empty( $post->ID ) ) { return; }
    ob_start( function ( $html ) use ( $post ) {
        return preg_replace_callback( '~<script type="application/ld\+json">(\{"@context":"https://schema\.org/?","@type":"JobPosting".*?\})</script>~s',
            function ( $m ) use ( $post ) {
                $data = json_decode( $m[1], true );
                if ( ! is_array( $data ) ) { return $m[0]; }
                $fixed = tj360_jp_fix( $data, $post );
                return '<script type="application/ld+json">' . wp_json_encode( $fixed, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE ) . '</script>';
            }, $html, 1 );
    } );
}, 1 );
